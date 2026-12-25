# Postgres Cluster Design

Stage 55 prepares a staged CloudNativePG Cluster custom resource only.

## Design

- API version: `postgresql.cnpg.io/v1`
- Kind: `Cluster`
- Namespace: `ai-platform`
- Cluster name: `ai-platform-postgres`
- Instances: `1`
- Storage request: `10Gi`

## Rationale

The current runtime-proof environment is single-node. Stage 55 therefore uses one instance for future controlled validation. Production high availability is explicitly deferred until multi-node hardware is available and accepted.

## Non-Goals

- No runtime activation.
- No active production GitOps reference.
- No real credentials.
- No raw Secret.
- No SealedSecret.
- No application connection.
- No public exposure.
- No backup activation.
