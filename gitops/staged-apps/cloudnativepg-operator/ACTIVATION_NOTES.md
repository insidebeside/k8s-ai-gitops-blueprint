# CloudNativePG Operator Activation Notes

- **Scheduled Activation**: The activation and reconciliation of these manifests will only occur in the future **Stage 50**.
- **Separation of Concerns**: The activation of global Custom Resource Definitions (CRDs) and the operator controller must remain strictly separated from the deployment of actual PostgreSQL database clusters.
- **Empty Database State**: There are absolutely no database instances, SQL pods, or storage claims defined in this directory.
