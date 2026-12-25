# k8s-ai-gitops-blueprint

A progressive-activation Kubernetes GitOps reference blueprint combining FluxCD, Cilium/eBPF networking, Bitnami Sealed Secrets, CloudNativePG, least-privilege Zero-Trust NetworkPolicies, enforceable Kyverno ClusterPolicies, a hardened FastAPI boundary service, and opt-in PostgreSQL and GPU/vLLM overlays.

Every active control-plane manifest is structured for staged activation, fail-closed security enforcement, and controlled rollback drills rather than single-shot cluster bootstrap.

## Flux Stage Dependency Graph

```mermaid
flowchart LR
  NS["stage12: ai-platform-namespaces"]
  CORE["stage12: ai-platform-core"]
  SKEL["stage13: ai-platform-app-skeleton"]
  CONTRACTS["stage14: ai-platform-infra-contracts"]
  NETPOL["stage15a: ai-platform-network-policies"]
  KYV["stage15b: ai-platform-kyverno-policies"]
  SSCTRL["stage32f: sealed-secrets-controller"]
  SECRETS["stage32g: ai-platform-secrets"]
  CNPG["stage51: cloudnativepg-operator<br/>(prune: false)"]
  HEALTH["stage16: health-placeholder"]
  CAPH["stage19: cabinet-api-placeholder"]
  API["stage25e: cabinet-api-real<br/>(REQUIRE_DB=true)"]

  subgraph OPT["Opt-In Overlays (Explicit Activation)"]
    PG["overlays/postgres-runtime<br/>stage59: postgres-cluster (prune: false)"]
    VLLM["overlays/gpu-vllm<br/>PVC + llm-api + vLLM"]
  end

  NS --> CORE
  CORE --> SKEL
  SKEL --> CONTRACTS
  NS --> NETPOL
  CORE --> NETPOL
  NS --> KYV
  CORE --> KYV
  NS --> SSCTRL
  SSCTRL --> SECRETS
  NS --> SECRETS
  NS --> CNPG
  CORE --> CNPG

  CONTRACTS --> HEALTH
  NETPOL --> HEALTH
  KYV --> HEALTH

  CONTRACTS --> CAPH
  NETPOL --> CAPH
  KYV --> CAPH

  CONTRACTS --> API
  NETPOL --> API
  KYV --> API
  SECRETS --> API

  CNPG -.-> PG
  SECRETS -.-> PG
  API -.->|"TCP 5432 (/readyz)"| PG
  API -.->|"TCP 8000 (llm-api)"| VLLM
```

## Flux Stage & Overlay Matrix

| Stage / Overlay | Flux Kustomization | Path | Dependencies | Responsibility |
| --- | --- | --- | --- | --- |
| `stage12` | `ai-platform-namespaces` | `gitops/clusters/production/namespaces` | Root `flux-system` | Base namespaces (`ai-platform`, `security`, `monitoring`) |
| `stage12` | `ai-platform-core` | `gitops/clusters/production/core` | `ai-platform-namespaces` | Inert core governance policy ConfigMaps |
| `stage13` | `ai-platform-app-skeleton` | `gitops/clusters/production/app-skeleton` | `ai-platform-core` | Declarative application module boundary ConfigMap |
| `stage14` | `ai-platform-infra-contracts` | `gitops/clusters/production/infra-contracts` | `ai-platform-app-skeleton` | Declarative storage, RAG, LLM, and secret contracts |
| `stage15a` | `ai-platform-network-policies` | `gitops/policies/network-policies` | `namespaces`, `core` | `default-deny-all`, `allow-dns`, least-privilege API and Postgres flows |
| `stage15b` | `ai-platform-kyverno-policies` | `gitops/policies/kyverno` | `namespaces`, `core` | `forbid-vllm-service-name`, `require-hardened-pods`, `require-image-digest` |
| `stage32f` | `sealed-secrets-controller` | `gitops/clusters/production/infrastructure/sealed-secrets` | `ai-platform-namespaces` | Bitnami Sealed Secrets controller HelmRelease |
| `stage32g` | `ai-platform-secrets` | `gitops/clusters/production/secrets` | `sealed-secrets-controller`, `namespaces` | Cluster-sealed `SealedSecret` objects (empty in public blueprint) |
| `stage51` | `cloudnativepg-operator` | `gitops/staged-apps/cloudnativepg-operator` | `namespaces`, `core` | Vendored CloudNativePG v1.29.1 operator (`prune: false`) |
| `stage16` | `ai-platform-health-placeholder` | `gitops/clusters/production/workloads/ai-platform-health-placeholder` | `infra-contracts`, `network-policies`, `kyverno-policies` | Digest-pinned non-root smoke workload |
| `stage19` | `ai-platform-cabinet-api-placeholder` | `gitops/clusters/production/workloads/ai-platform-cabinet-api-placeholder` | `infra-contracts`, `network-policies`, `kyverno-policies` | Digest-pinned API boundary placeholder |
| `stage25e` | `ai-platform-cabinet-api-real` | `gitops/staged-apps/cabinet-api-real` | `infra-contracts`, `network-policies`, `kyverno-policies`, `secrets` | Hardened FastAPI Deployment (`REQUIRE_DB=true`, fail-closed `/readyz`) |
| Opt-in `stage59` | `postgres-cluster` | `gitops/overlays/postgres-runtime` -> `gitops/staged-apps/postgres-cluster` | `cloudnativepg-operator`, `ai-platform-secrets`, `namespaces`, `core` | PostgreSQL 18.3 Cluster (`prune: false`) + `ScheduledBackup`, enabled after sealing credentials |
| Opt-in GPU | External Flux sync | `gitops/overlays/gpu-vllm` | NVIDIA RuntimeClass + GPU Operator | `model-cache-pvc`, `llm-api` Service, hardened vLLM Deployment (`--kv-cache-dtype auto`) |

## Key Engineering Decisions

1. **Hard ban on Kubernetes `Service` named `vllm`:**
   Kubernetes injects `<SERVICE>_PORT=tcp://<ip>:<port>` into pods in the same namespace. A Service named `vllm` injects `VLLM_PORT=tcp://...`, which collides with vLLM's integer port variable and crashes startup. Both `scripts/preflight/check-gitops-layout.sh` and `gitops/policies/kyverno/forbid-vllm-service-name.yaml` block `Service/vllm`. Inference Services must be named `llm-api`.
2. **Fail-closed FastAPI readiness and unified secret contract:**
   `apps/cabinet-api` resolves PostgreSQL configuration from `DATABASE_URL` or discrete `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, and `PGPASSWORD` variables matching the CloudNativePG `ai-platform-postgres-app-credentials` Secret (`database`, `username`, `password`). With `REQUIRE_DB=true` (default in production manifests and code), `/readyz` returns HTTP `503` whenever credentials are missing or PostgreSQL is unreachable, logs exceptions server-side, and returns only a sanitized JSON payload (`{"status": "not_ready", "db": "unavailable"}`).
3. **CRD and database data safety (`prune: false`):**
   Both `stage51-cnpg-operator-sync.yaml` and `gitops/overlays/postgres-runtime/stage59-postgres-cluster-sync.yaml` set `prune: false` so GitOps rollbacks cannot cascade-delete CloudNativePG CRDs or wipe PostgreSQL `Cluster` custom resources.
4. **No default bootstrap deadlock:**
   Because `gitops/clusters/production/secrets/kustomization.yaml` intentionally ships empty (`resources: []`), PostgreSQL Cluster activation lives in the opt-in overlay `gitops/overlays/postgres-runtime/` so default Flux bootstrap never deadlocks waiting for manually sealed secrets.
5. **Enforced Pod security and digest pinning:**
   All active and placeholder workloads are pinned by `@sha256:` digest and enforce `automountServiceAccountToken: false`, `runAsNonRoot: true`, numeric non-zero `runAsUser`/`runAsGroup`, `seccompProfile.type: RuntimeDefault`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, and `capabilities.drop: [ALL]`, verified by Kyverno `ClusterPolicy` tests.
6. **Default `--kv-cache-dtype auto` for hybrid Mamba/Attention models:**
   `gitops/overlays/gpu-vllm/deployment-vllm.yaml` defaults to `--kv-cache-dtype auto` rather than forcing FP8 KV cache quantization. See the companion benchmark research in [vllm-quant-breakpoint-bench](https://github.com/insidebeside/vllm-quant-breakpoint-bench).

## CI Static Verification vs Live Cluster Prerequisites

This repository separates what automated CI proves statically from what must be provisioned on a live Kubernetes cluster.

| Verification Scope | Automated in CI (No Cluster Required) | Live Cluster Prerequisite (Operator Action) |
| --- | --- | --- |
| Manifest & schema integrity | `yamllint`, `kustomize build` across all 16 targets, `kubeconform -strict` | Target Kubernetes API server (k0s / upstream K8s) with FluxCD v2.8.7 bootstrapped |
| Admission policy enforcement | `kyverno test` against positive and negative fixtures (`forbid-vllm-service-name`, `require-hardened-pods`, `require-image-digest`) | Kyverno controller and `kyverno.io/v1` CRDs pre-installed before reconciling `stage15b` |
| Network segmentation | Schema and layout validation of `default-deny-all`, `allow-dns`, and least-privilege API/PostgreSQL NetworkPolicies | CNI supporting Kubernetes `NetworkPolicy` (e.g., Cilium/eBPF) and labeled `ingress-nginx` / `ai-platform.io/api-client: "true"` clients |
| Application & container hygiene | `ruff`, `pytest` (all `/readyz` fail-closed and sanitization paths), `docker build` | Build and push `apps/cabinet-api` to your registry and replace placeholder `@sha256:0000...` digests |
| Secrets & PostgreSQL activation | `gitleaks`, `make check-leaks`, `shellcheck`, SealedSecret example schema validation | Seal `ai-platform-postgres-app-credentials` with `kubeseal` into `gitops/clusters/production/secrets/`, then enable `gitops/overlays/postgres-runtime` |
| GPU / vLLM inference overlay | `kustomize build` + `kubeconform` on `pvc-model-cache.yaml`, `service-llm-api.yaml`, `deployment-vllm.yaml` | Pre-installed NVIDIA GPU Operator, `runtimeClassName: nvidia`, StorageClass for `model-cache-pvc`, and verified `vllm/vllm-openai` digest |

## Local Validation Quickstart

Run all local static gates without a Kubernetes cluster:

```bash
make check
```

To add private/local leak-scan patterns without modifying tracked files, create a gitignored `.local-scan-patterns` file (one regular expression per line).

## Related Repositories

- [vllm-quant-breakpoint-bench](https://github.com/insidebeside/vllm-quant-breakpoint-bench): Empirical quantization, KV-cache, and CUDA kernel breakpoint research for vLLM serving across A100, RTX PRO 6000, and B200 GPUs.

## License

Apache License 2.0. See [LICENSE](LICENSE).
