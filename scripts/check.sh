#!/usr/bin/env bash
# Quality gate: lint, format check, tests. Extra args go to pytest.
#   scripts/check.sh
#   scripts/check.sh -k labeller
set -uo pipefail
cd "$(dirname "$0")/.."

if [[ ! -f pyproject.toml ]]; then
  echo "[check] no pyproject.toml yet (run T01 first)"; exit 1
fi

fail=0
echo "== ruff check =="; uv run ruff check . || fail=1
echo "== ruff format --check =="; uv run ruff format --check . || fail=1
echo "== pytest =="; uv run pytest -q "$@" || fail=1

[[ $fail -eq 0 ]] && echo "[check] PASS" || echo "[check] FAIL"
exit $fail
