# Staged PostgreSQL Cluster

Status: OPT_IN_OVERLAY_ACTIVATION

This directory contains the CloudNativePG `Cluster` and `ScheduledBackup` manifests for the `ai-platform` PostgreSQL database.
It is NOT reconciled by the default production bootstrap chain because `gitops/clusters/production/secrets/kustomization.yaml` intentionally ships empty (`resources: []`).

## Activation Path

Runtime activation is provided through the explicit opt-in overlay at `gitops/overlays/postgres-runtime/`:

1. Seal `ai-platform-postgres-app-credentials` using `postgres-credentials-sealedsecret.example.yaml` and commit it under `gitops/clusters/production/secrets/`.
2. Enable `gitops/overlays/postgres-runtime` in `gitops/clusters/production/flux-system/kustomization.yaml`.
3. Confirm the `ai-platform-postgres` Cluster reaches healthy state and `ai-platform-cabinet-api-real` passes `/readyz`.
