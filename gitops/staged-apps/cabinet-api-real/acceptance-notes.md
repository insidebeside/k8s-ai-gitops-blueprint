# Acceptance Notes

- Manifests are isolated and not included in active GitOps paths.
- Deployment uses a non-secret placeholder image (`nginxinc/nginx-unprivileged:stable-alpine`).
- No Service manifest is present to prevent accidental service collision with the active placeholder.
- Security constraints are strictly enforced (`runAsNonRoot: true`, `allowPrivilegeEscalation: false`, drop `ALL` capabilities).
- Resource requests and limits are minimal.
