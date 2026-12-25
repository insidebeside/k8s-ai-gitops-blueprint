# k8s-ai-gitops-blueprint

A progressive-activation Kubernetes GitOps reference blueprint combining FluxCD, Bitnami Sealed Secrets, CloudNativePG, Zero-Trust NetworkPolicies, enforceable Kyverno ClusterPolicies, and an optional GPU/vLLM inference overlay.
Every active control-plane manifest is structured for staged activation and controlled rollback drills rather than single-shot cluster bootstrap.
This repository is an infrastructure and platform-engineering blueprint, not a turnkey AI application runtime; GPU/vLLM serving and full application logic remain explicitly isolated as optional overlays and minimal service boundaries.

## Architecture

```mermaid
flowchart LR
  subgraph CP["Validated Control Plane (CPU / Active GitOps Path)"]
    direction TB
    Flux["FluxCD v2.8.7<br/>Staged Kustomizations"]
    SS["Bitnami Sealed Secrets<br/>HelmRelease + Example Templates"]
    NP["Zero-Trust NetworkPolicies<br/>default-deny + DNS + API->PG"]
    KY["Kyverno ClusterPolicies<br/>Service/vllm ban + Hardened Pods + Digest Pin"]
    API["apps/cabinet-api<br/>Non-Root FastAPI (/healthz, /livez, /readyz)"]
    CNPG["CloudNativePG v1.29.1<br/>prune: false CRD Safety"]
    PG["PostgreSQL 18.3 Cluster<br/>+ ScheduledBackup (S3/MinIO)"]

    Flux --> SS
    Flux --> NP
    Flux --> KY
    Flux --> API
    Flux --> CNPG
    CNPG --> PG
    API -->|"TCP 5432 (SELECT 1 /readyz)"| PG
  end

  subgraph GPU["Optional GPU / vLLM Overlay (gitops/overlays/gpu-vllm)"]
    direction TB
    GPUOp["NVIDIA GPU Operator<br/>(example HelmRelease)"]
    SVC["Service: llm-api:8000<br/>(Service/vllm forbidden)"]
    VLLM["vLLM Deployment<br/>--kv-cache-dtype auto"]
    BENCH["Benchmark Job Template<br/>vllm-quant-breakpoint-bench"]

    GPUOp -.-> VLLM
    SVC --> VLLM
    BENCH -.->|"HTTP :8000/v1"| SVC
  end

  API -.->|"Optional internal inference"| SVC
```

## Key Production Design Decisions

1. **Hard ban on Kubernetes `Service` named `vllm`:**
   Kubernetes automatically injects `<SERVICE>_PORT=tcp://<ip>:<port>` environment variables into pods in the same namespace. A Service named `vllm` injects `VLLM_PORT=tcp://...`, which collides with vLLM's integer port configuration and crashes startup. This repo enforces the ban in both preflight checks (`scripts/preflight/check-gitops-layout.sh`) and an enforceable Kyverno policy (`gitops/policies/kyverno/forbid-vllm-service-name.yaml`). Inference Services must be named `llm-api`.
2. **CloudNativePG operator CRD protection (`prune: false`):**
   `gitops/clusters/production/flux-system/stage51-cnpg-operator-sync.yaml` explicitly sets `prune: false`. Removing the operator Kustomization during a GitOps rollback will not cascade-delete CloudNativePG CRDs or wipe live PostgreSQL `Cluster` custom resources.
3. **Staged progressive activation and rollback drills:**
   Flux `Kustomization` resources are split into explicit dependency stages (`namespaces -> core -> app-skeleton -> infra-contracts -> workloads / secrets / cnpg-operator -> postgres-cluster`) so each layer can be validated, rolled back, and rolled forward independently.
4. **Hardened, non-root, digest-pinned workloads by default:**
   Workloads enforce `runAsNonRoot: true`, numeric UID/GID `10001:10001`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `seccompProfile: RuntimeDefault`, `capabilities.drop: [ALL]`, `automountServiceAccountToken: false`, and `@sha256:` image digest pinning, backed by Kyverno `ClusterPolicy` rules and `kyverno test` fixtures.
5. **Default `--kv-cache-dtype auto` for hybrid Mamba/Attention models:**
   The optional vLLM overlay (`gitops/overlays/gpu-vllm/deployment-vllm.yaml`) defaults to `--kv-cache-dtype auto` rather than forcing FP8 KV cache quantization, which breaks or degrades hybrid Mamba/Attention architectures. For empirical quantization breakpoint measurements across model families, see the companion benchmark suite: [vllm-quant-breakpoint-bench](https://github.com/insidebeside/vllm-quant-breakpoint-bench).

## Repository Layout

| Path | Purpose |
| --- | --- |
| `apps/cabinet-api/` | Minimal hardened FastAPI platform service (`/`, `/healthz`, `/livez`, `/readyz`, `/version`), non-root `Containerfile`, and `pytest` unit test suite |
| `gitops/clusters/production/` | FluxCD v2.8.7 control-plane sync manifests, namespaces, core ConfigMaps, Sealed Secrets HelmRelease + example template, and baseline workloads |
| `gitops/staged-apps/` | Progressive-activation packages: `cabinet-api-real`, `cloudnativepg-operator` (vendored v1.29.1), and `postgres-cluster` (PostgreSQL 18.3 + `ScheduledBackup`) |
| `gitops/policies/network-policies/` | Zero-Trust Kubernetes `NetworkPolicy` set (`default-deny-all`, `allow-dns`, `allow-api-to-postgres`) |
| `gitops/policies/kyverno/` | Enforceable Kyverno `ClusterPolicy` manifests (`forbid-vllm-service-name`, `require-hardened-pods`, `require-image-digest`) and `kyverno test` fixtures |
| `gitops/overlays/gpu-vllm/` | Optional GPU/vLLM Kustomize overlay (`llm-api` Service, hardened vLLM Deployment, GPU Operator example, and benchmark Job template) |
| `scripts/preflight/` | Read-only static layout and secret preflight scripts |
| `.github/workflows/ci.yml` | Automated CI pipeline (`yamllint`, `kustomize build`, `kubeconform`, `kyverno test`, `shellcheck`, `gitleaks`, `ruff`, `pytest`, container build) |

## Local Validation Quickstart

Run all local static gates without needing a Kubernetes cluster:

```bash
make check
```

`make check` validates:
- YAML syntax across all `.yaml`/`.yml` files (`yaml.safe_load_all`)
- Shell syntax (`bash -n`) on all `.sh` scripts
- GitOps layout and `Service/vllm` prohibition (`scripts/preflight/check-gitops-layout.sh`)
- `apps/cabinet-api` unit tests (`pytest`) covering `/`, `/healthz`, `/livez`, `/version`, and `/readyz` (healthy, failing, and unconfigured DB paths)
- Repository-wide secret and internal-identifier leak scan

## Secrets & Live Cluster Activation

No real secrets, kubeconfigs, or cluster-encrypted `SealedSecret` ciphertexts are committed to this repository. Before activating on a target cluster:

1. Update `spec.url` in `gitops/clusters/production/flux-system/gotk-sync.yaml` to point to your fork.
2. Seal cluster-specific registry and database secrets using `kubeseal` from the `*.example.yaml` templates in `gitops/clusters/production/secrets/` and `gitops/staged-apps/postgres-cluster/`.
3. Replace placeholder `@sha256:0000...` digests in workload manifests with digests built from your own registry.

## Related Repositories

- [vllm-quant-breakpoint-bench](https://github.com/insidebeside/vllm-quant-breakpoint-bench): Empirical quantization and KV-cache breakpoint benchmarks for vLLM serving, integrated via `gitops/overlays/gpu-vllm/benchmark-job.example.yaml`.

## License

Apache License 2.0. See [LICENSE](LICENSE).
