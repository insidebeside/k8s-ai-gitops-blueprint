# Storage Requirements

The staged Cluster manifest requests bounded placeholder storage:

- Size: `10Gi`
- Scope: future CloudNativePG-managed database storage.
- Runtime creation: forbidden in Stage 55.

No PVC, PV, or StorageClass is created by Stage 55 because the staged Cluster custom resource is not applied and is not referenced by active production GitOps.

Future activation must confirm:

- PVC naming and retention policy.
- Backup and restore plan.
- Storage capacity for the target hardware.
- Rollback and data retention decision gates.
