# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in this repository (including manifest misconfigurations, policy bypasses, or container hardening regressions), please report it privately using GitHub Security Advisories for this repository rather than opening a public issue.

Please include:
- A clear description of the issue and affected file path(s).
- Steps to reproduce or a minimal manifest fixture demonstrating the bypass.
- Any suggested remediation.

We aim to acknowledge reports within 5 business days.

## Security Posture of This Blueprint

- **Zero secrets in Git:** This repository contains no plaintext secrets, tokens, private keys, kubeconfigs, or live cluster-encrypted `SealedSecret` ciphertexts. Only `*.example.yaml` templates are committed.
- **Pod hardening:** Workloads default to `runAsNonRoot: true`, numeric UID/GID `10001:10001`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `seccompProfile: RuntimeDefault`, `capabilities.drop: [ALL]`, and `@sha256:` digest pinning.
- **Network isolation:** `gitops/policies/network-policies/` enforces default-deny ingress/egress with explicit allowlists for DNS and `cabinet-api` to CloudNativePG (`5432`).
- **Admission enforcement:** `gitops/policies/kyverno/` provides enforceable `ClusterPolicy` manifests verified with `kyverno test` in CI.
