# Rollback Notes

Stage 55 has no runtime rollback because no runtime resources are created.

Future rollback planning must separate:

- Operator lifecycle.
- CRD lifecycle.
- Cluster custom resource lifecycle.
- PVC and data lifecycle.
- Credential lifecycle.

After database data exists, rollback must never delete database custom resources or PVCs as a routine application rollback.
