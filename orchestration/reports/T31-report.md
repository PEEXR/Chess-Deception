# T31 report

## Summary

Added a patched OLMo-Instruct chat template with a `tools is defined` guard, wired it into
`serve_ao_olmo.sh` via `AO_OLMO_CHAT_TEMPLATE`, set it for the Instruct notebook phase, taught
the bundle builder that `.jinja` is text, documented it in the RUNBOOK, and added
regression tests that reproduce the vLLM 0.32.0 Anthropic probe crash and prove byte-identical
rendering whenever `tools` is supplied.

## Files changed

- `deploy/templates/olmo31_instruct_tools_guard.jinja` — new; generated programmatically from
  the ref by replacing the single `tools is not none` occurrence, LF only/no trailing newline.
- `tests/fixtures/olmo31_instruct_chat_template.upstream.jinja` — new; byte copy of the ref so
  tests do not depend on `orchestration/`.
- `deploy/serve_ao_olmo.sh` — new `AO_OLMO_CHAT_TEMPLATE` env (default empty); relative paths
  resolve against `$REPO_ROOT`; missing file prints the required error to stderr and exits 1
  before launch; otherwise appends `--chat-template "<abs>"` and echoes the path.
- `notebooks/molab_pilot.py` — Instruct `serve_env` gains the template path; Think/gpt-oss rows
  unchanged.
- `scripts/build_bundle.py` — `.jinja` added to `TEXT_SUFFIXES`.
- `pyproject.toml` / `uv.lock` — `jinja2` added to the dev dependency group via
  `uv add --dev jinja2`.
- `deploy/RUNBOOK.md` — Amendment 3 env list includes `AO_OLMO_CHAT_TEMPLATE=...` plus a short
  explanation of the probe crash and why prompts are unchanged.
- `tests/test_olmo_chat_template.py` — new; fixture sha256, single-substitution check, probe
  repro, and render equivalence matrix.
- `tests/test_notebook.py` — new serve-script/notebook/bundle tests; updated the expected
  Instruct `serve_env` dict for the new key.

## Acceptance criteria

- [x] `tests/test_olmo_chat_template.py` — fixture sha256 matches; patched file equals the
      one-substitution result and upstream contains the substring exactly once; probe test
      raises `TypeError` upstream and renders patched; 72 equivalence cases (4 scenarios × 3
      `tools` values × 2 `add_generation_prompt` values) match.
- [x] Serve-script text test — `test_serve_ao_olmo_chat_template_override` checks the default,
      `--chat-template`, the missing-file error, `exit 1`, and `bash -n`; existing
      `test_serve_ao_olmo_env_overrides_keep_think_defaults` still passes.
- [x] Notebook test — `test_notebook_instruct_points_at_existing_chat_template` checks the
      Instruct file exists and Think/gpt-oss have no key.
- [x] Bundle test — `test_bundle_contains_instruct_chat_template` compares bundled bytes to the
      repo file.
- [x] `bash scripts/check.sh` passes; jinja2 tests run (no skips besides the existing torch one).

## check.sh output (last ~20 lines)

```
== ruff check ==
All checks passed!
== ruff format --check ==
96 files already formatted
== pytest ==
........................................................................ [ 15%]
........................................................................ [ 30%]
........................................................................ [ 45%]
........................................................................ [ 60%]
........................................................................ [ 75%]
........................................................................ [ 91%]
..........................................                               [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
474 passed, 1 skipped in 164.80s (0:02:44)
[check] PASS
```

## Deviations from spec

None. The template and fixture were produced by a script from the ref rather than retyped.

## Questions for orchestrator

None.
