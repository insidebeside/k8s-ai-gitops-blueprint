# Secret Sealing Notes

Stage 57 generates and seals Postgres application credentials for future activation only.

- Raw password material is generated only under `/tmp`.
- Raw password material is not committed.
- Raw Secret YAML is not committed.
- The committed credential file is an encrypted SealedSecret only.
- The runtime Secret is not created in Stage 57.
- The staged SealedSecret is not active until a future GitOps activation stage references this staged package from active production GitOps.
- Future Stage 58/59 work must confirm the materialized Secret after activation without printing secret values.
