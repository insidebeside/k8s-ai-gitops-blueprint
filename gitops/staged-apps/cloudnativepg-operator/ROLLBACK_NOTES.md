# CloudNativePG Operator Rollback Notes

- **Pre-Activation Rollback**: While these manifests remain entirely staged, rollback consists simply of using standard `git revert` or deleting the staged directory.
- **Post-Activation CRD Risk**: Once the operator is activated and CRDs are deployed to the cluster, **CRD rollback is a special case and must never be performed casually.** Deleting an active CRD triggers immediate destruction of all associated database instances and claims.
- **No Manual Deletion**: Manual execution of `kubectl delete` against operator components or CRDs is strictly forbidden without an explicitly approved emergency "break-glass" stage.
