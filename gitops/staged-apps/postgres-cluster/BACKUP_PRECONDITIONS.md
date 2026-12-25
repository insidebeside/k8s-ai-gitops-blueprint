# Backup Preconditions

Backup activation is not part of Stage 55.

Before a Postgres Cluster can be activated, the repository must contain an accepted backup and restore plan that defines:

- Backup target and retention.
- Restore drill requirements.
- Recovery point and recovery time expectations.
- Proof capture procedure.
- Failure handling.

No backup custom resource or object store credential is created in Stage 55.
