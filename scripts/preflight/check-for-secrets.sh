#!/usr/bin/env bash
set -euo pipefail

echo "=== Secret scan ==="

if ! command -v detect-secrets >/dev/null 2>&1; then
  echo "ERROR: detect-secrets is not installed"
  exit 1
fi

TMP_BASELINE="$(mktemp)"
trap 'rm -f "$TMP_BASELINE"' EXIT

detect-secrets scan --exclude-files '(^|/)(MANIFEST.*\.json|SHA256SUMS.*|.*sha256.*|.*SHA256.*)$' --exclude-files '^docs/dossier/.*$' --exclude-files '(^|/)\.secrets\.baseline$' --exclude-files '^\.git/.*$' --exclude-lines '.*Sealed Secrets.*' --exclude-lines '.*SECRETS_HANDOVER.*' --exclude-lines '.*secret rotation.*' . > "$TMP_BASELINE"

COUNT="$(jq '.results | to_entries | length' "$TMP_BASELINE")"

echo "Secret finding files: ${COUNT}"

if [ "$COUNT" != "0" ]; then
echo "ERROR: potential secrets detected."
jq '.results' "$TMP_BASELINE"
exit 1
fi

echo "PASS: no unapproved secrets detected"
