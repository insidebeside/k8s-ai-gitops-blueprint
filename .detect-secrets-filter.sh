#!/usr/bin/env bash
set -euo pipefail

detect-secrets scan \
  --exclude-files '(^|/)(MANIFEST.*\.json|SHA256SUMS.*|.*sha256.*|.*SHA256.*)$' \
  --exclude-files '^docs/dossier/.*$' \
  --exclude-files '(^|/)\.secrets\.baseline$' \
  --exclude-files '^\.git/.*$' \
  --exclude-lines '.*Sealed Secrets.*' \
  --exclude-lines '.*SECRETS_HANDOVER.*' \
  --exclude-lines '.*secret rotation.*' \
  . > .secrets.baseline
