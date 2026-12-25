# Opt-In PostgreSQL Runtime Overlay

This overlay activates the CloudNativePG `Cluster` and `ScheduledBackup` manifests located in `gitops/staged-apps/postgres-cluster/`.

## Why This Overlay Is Opt-In

The default production Flux stage chain in `gitops/clusters/production/flux-system/kustomization.yaml` intentionally keeps `gitops/clusters/production/secrets/kustomization.yaml` empty (`resources: []`) because no real encrypted credentials are committed to the public blueprint.
Reconciling `postgres-cluster` with `wait: true` before sealing `ai-platform-postgres-app-credentials` would deadlock Flux reconciliation waiting for a missing Kubernetes `Secret`.

## Activation Prerequisites

1. Ensure the default control plane has reconciled through `cloudnativepg-operator` (`stage51`) and `sealed-secrets-controller` (`stage32f`).
2. Generate and seal `ai-platform-postgres-app-credentials` in namespace `ai-platform` using `kubeseal` from `gitops/staged-apps/postgres-cluster/postgres-credentials-sealedsecret.example.yaml` (keys: `database`, `username`, `password`).
3. Commit the resulting SealedSecret manifest under `gitops/clusters/production/secrets/` and list it in `gitops/clusters/production/secrets/kustomization.yaml`.
4. Add `../../../overlays/postgres-runtime` to `gitops/clusters/production/flux-system/kustomization.yaml` (or apply the Flux `Kustomization` directly from this overlay).
5. Verify the `ai-platform-postgres` Cluster reaches `Cluster in healthy state` and that `ai-platform-cabinet-api-real` `/readyz` transitions from `503` to `200` (`{"status": "ready", "db": "ok"}`).

## Data Safety

`stage59-postgres-cluster-sync.yaml` sets `prune: false` so removing or rolling back the Flux `Kustomization` does not cascade-delete the PostgreSQL `Cluster` custom resource or its PVCs.
