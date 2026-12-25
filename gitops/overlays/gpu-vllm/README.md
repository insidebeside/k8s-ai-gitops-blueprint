# Optional GPU / vLLM Inference Overlay

> **Cluster Prerequisites (External to This Overlay):**
> This overlay requires a target cluster that already provides:
> 1. A configured `RuntimeClass` named `nvidia` (`runtimeClassName: nvidia`).
> 2. A pre-installed NVIDIA GPU Operator (or equivalent NVIDIA device plugin and container toolkit exposing `nvidia.com/gpu` extended resources).
> 3. A default `StorageClass` (or an explicit `storageClassName` set in `pvc-model-cache.yaml`) capable of provisioning `model-cache-pvc`.
>
> Note: `gpu-operator-helmrelease.example.yaml` in this directory is a **non-active reference template only**. It is intentionally excluded from `kustomization.yaml` because GPU driver/toolkit lifecycle settings are host-OS and cluster-specific.

## Included Active Resources (When Activated)

- `pvc-model-cache.yaml`: `PersistentVolumeClaim` (`model-cache-pvc`, `100Gi`, `ReadWriteOnce`) mounted at `/cache/huggingface`.
- `service-llm-api.yaml`: `ClusterIP` Service named `llm-api` on port `8000` (enforcing the hard prohibition against naming any Service `vllm`, which causes Kubernetes to inject `VLLM_PORT=tcp://...` and crash vLLM startup).
- `deployment-vllm.yaml`: Hardened, non-root (`10001:10001`), read-only root filesystem vLLM Deployment defaulting to `--kv-cache-dtype auto`.

## Non-Active Reference Templates

- `gpu-operator-helmrelease.example.yaml`: Example Flux `HelmRelease` for NVIDIA GPU Operator.
- `benchmark-job.example.yaml`: Example hardened Kubernetes `Job` template for running [vllm-quant-breakpoint-bench](https://github.com/insidebeside/vllm-quant-breakpoint-bench) against `http://llm-api.ai-platform.svc.cluster.local:8000/v1`.

## Activation Checklist

1. Confirm cluster prerequisites above (`kubectl get runtimeclass nvidia` and `nvidia.com/gpu` allocatable on target GPU nodes).
2. Review `pvc-model-cache.yaml` (`storageClassName` and capacity) for your target model size.
3. Replace the placeholder `@sha256:0000...` image digest in `deployment-vllm.yaml` with a verified immutable `vllm/vllm-openai` digest.
4. Reference `gitops/overlays/gpu-vllm` from a dedicated Flux `Kustomization` once the GPU node pool is ready.
