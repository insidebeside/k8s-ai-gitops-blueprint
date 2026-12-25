.PHONY: check check-yaml check-bash check-layout check-test check-leaks

PYTHON ?= python3

check: check-yaml check-bash check-layout check-test check-leaks
	@echo "ALL LOCAL CHECKS PASSED"

check-yaml:
	@$(PYTHON) -B -c 'import os, yaml; files = sorted(os.path.join(r, f) for r, ds, fs in os.walk(".") if (ds.__setitem__(slice(None), [d for d in ds if d not in (".git", ".venv", "__pycache__", ".pytest_cache")]) or True) for f in fs if f.endswith((".yaml", ".yml"))); [list(yaml.safe_load_all(open(p, encoding="utf-8"))) for p in files]; print(f"YAML parsed: {len(files)} files, errors: 0")'

check-bash:
	@for s in .detect-secrets-filter.sh scripts/preflight/*.sh; do \
		[ -f "$$s" ] || continue; \
		bash -n "$$s" && echo "OK bash -n: $$s"; \
	done

check-layout:
	@./scripts/preflight/check-gitops-layout.sh

check-test:
	@if command -v pytest >/dev/null 2>&1; then \
		PYTHONPATH=apps/cabinet-api pytest -q apps/cabinet-api/tests; \
	elif command -v uv >/dev/null 2>&1; then \
		PYTHONPATH=apps/cabinet-api uv run --no-project --with fastapi --with httpx --with pytest pytest -q apps/cabinet-api/tests; \
	else \
		echo "ERROR: install pytest or uv to run unit tests" >&2; exit 1; \
	fi

check-leaks:
	@$(PYTHON) -B -c 'import os, re, sys; patterns = ["INTERNAL_TEST_MARKER_" + "DO_NOT_COMMIT", "PRIVATE_INFRA_PLACEHOLDER_" + "DO_NOT_COMMIT", "-----BEGIN " + "(RSA |EC |OPENSSH )?PRIVATE KEY-----", r"Ag[A-Za-z0-9+/]{60,}"]; extra_file = ".local-scan-patterns"; extra = [line.strip() for line in open(extra_file, encoding="utf-8") if line.strip() and not line.lstrip().startswith("#")] if os.path.isfile(extra_file) else []; pat = re.compile("|".join(patterns + extra), re.I); skip_dirs = {".git", ".venv", "__pycache__", ".pytest_cache"}; skip_files = {extra_file}; hits = [(os.path.join(r, f), i) for r, ds, fs in os.walk(".") if (ds.__setitem__(slice(None), [d for d in ds if d not in skip_dirs]) or True) for f in sorted(fs) if f not in skip_files for i, line in enumerate(open(os.path.join(r, f), encoding="utf-8", errors="ignore").read().splitlines(), 1) if pat.search(line)]; print(f"Leak scan hits: {len(hits)} (extra patterns: {len(extra)})"); [print(f"  LEAK: {p}:{i}") for p, i in hits]; sys.exit(1 if hits else 0)'
