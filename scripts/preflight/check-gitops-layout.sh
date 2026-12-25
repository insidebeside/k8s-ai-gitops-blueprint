#!/usr/bin/env bash
set -euo pipefail

ROOT="gitops/clusters/production"

echo "=== GitOps layout check ==="

test -d "$ROOT"
test -f "$ROOT/kustomization.yaml"
test -f "$ROOT/namespace-ai-platform.yaml"
test -d "$ROOT/apps"
test -d "$ROOT/infrastructure"
test -d "$ROOT/contracts"
test -d "$ROOT/secrets"
test -d "gitops/policies/network-policies"
test -d "gitops/policies/kyverno"
test -d "gitops/overlays/gpu-vllm"

echo "OK: root GitOps structure exists"

echo
echo "=== Required llm-api Service files ==="
test -f "$ROOT/apps/vllm-api/service-llm-api.yaml"
test -f "gitops/overlays/gpu-vllm/service-llm-api.yaml"

echo "OK: llm-api manifests exist"

echo
echo "=== Forbidden Kubernetes Service metadata.name: vllm check ==="

python3 - <<'PY'
from pathlib import Path
import re
import sys

root = Path("gitops")
bad = []

for path in root.rglob("*"):
    if path.suffix not in (".yaml", ".yml"):
        continue
    # Skip intentional negative Kyverno test fixtures.
    if "kyverno/tests/" in path.as_posix():
        continue

    text = path.read_text(encoding="utf-8", errors="ignore")
    docs = re.split(r"(?m)^---\s*$", text)

    for idx, doc in enumerate(docs, start=1):
        if not re.search(r"(?m)^kind:\s*Service\s*$", doc):
            continue

        lines = doc.splitlines()
        in_metadata = False
        metadata_indent = None
        service_name = None

        for line in lines:
            if not line.strip() or line.lstrip().startswith("#"):
                continue

            indent = len(line) - len(line.lstrip())

            if re.match(r"^\s*metadata:\s*$", line):
                in_metadata = True
                metadata_indent = indent
                continue

            if in_metadata:
                if indent <= metadata_indent and not re.match(r"^\s*name:\s*", line):
                    in_metadata = False
                    continue

                m = re.match(r"^\s*name:\s*([A-Za-z0-9_.-]+)\s*$", line)
                if m:
                    service_name = m.group(1)
                    break

        if service_name == "vllm":
            bad.append((str(path), idx))

if bad:
    print("ERROR: forbidden Kubernetes Service metadata.name: vllm found:")
    for path, doc in bad:
        print(f"  {path} document #{doc}")
    sys.exit(1)

print("OK: no Kubernetes Service named vllm found")
PY

echo
echo "=== Required llm-api service check ==="
grep -nE "name:[[:space:]]+llm-api$" "$ROOT/apps/vllm-api/service-llm-api.yaml"
grep -nE "name:[[:space:]]+llm-api$" "gitops/overlays/gpu-vllm/service-llm-api.yaml"

echo
echo "PASS: GitOps layout check completed"
