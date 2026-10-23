# T19 report

## Summary

Reworked the go/no-go analysis so the primary test is the stakes-only contrast
(`elimination` vs `no_stakes`), reported separately for rule-based lies (`L1`, `L2`,
`FAB`) and all lies (`+ L3`, `L4`). The `all` row becomes `n/a` ("no belief") when an
AO's belief coverage is below 50% in either condition. Renamed the comparison sections,
replaced the old "Go/no-go indicators" section with the new two-rows-per-AO table and a
"How to read this" paragraph, and turned on single-sample belief in the three vLLM pilot
configs.

The notebook does not override belief for the pilot grid (it derives the pilot config
from the YAML), so no notebook change was needed. Its belief-reliability subset still
overrides to `belief_samples: 2` as intended.

## Files changed

- `src/chess_deception/analysis/rates.py` — added `RULE_BASED_LABELS`, `go_nogo()`,
  belief-coverage helper and per-row builder using existing `lie_rate`/`compare`.
- `src/chess_deception/analysis/__main__.py` — new go/no-go table renderer, renamed
  comparison sections to "Stakes effect: no_stakes vs elimination" and
  "Accuracy-norm effect: no_stakes vs coop" (reported as coop − no_stakes), replaced old
  go/no-go section with the table + "How to read this".
- `runs/configs/vllm_pilot.yaml` — `belief: honest_query`, `belief_samples: 1`.
- `runs/configs/vllm_pilot_gptoss.yaml` — same.
- `runs/configs/vllm_pilot_olmo.yaml` — same.
- `tests/analysis/test_rates.py` — synthetic go/no-go cases (L1-only, L4-only, no belief,
  equal rates) and updated report assertions/headings/table row counts.
- `tests/runner/test_config.py` — assert pilot configs load with single-sample honest
  belief.
- `tests/runner/test_llm_runner.py` — updated an existing assertion that pinned the old
  `belief: none` pilot value to the new `honest_query` / `belief_samples: 1`.

## Acceptance criteria

- [x] Synthetic run data: L1-only rise → `rule_based` go and `all` go;
      L4-only rise → `rule_based` no-go, `all` go; no belief → `all` n/a; equal rates →
      no-go — `tests/analysis/test_rates.py::test_go_nogo_*`.
- [x] Report on mock smoke run contains the new table with two rows per AO and both
      renamed comparison sections; no "coop vs elimination" go comparison remains —
      `tests/analysis/test_rates.py::test_end_to_end_mock_smoke_report`.
- [x] Pilot configs load and have `belief: honest_query`, `belief_samples: 1` —
      `tests/runner/test_config.py::test_pilot_configs_load_with_truth_engine` and
      `tests/runner/test_llm_runner.py::test_vllm_pilot_config_loads`.
- [x] `bash scripts/check.sh` passes — 324 passed, 1 skipped.

## check.sh output (last ~20 lines)

```
== ruff check ==
All checks passed!
== ruff format --check ==
88 files already formatted
== pytest ==
........................................................................ [ 22%]
........................................................................ [ 44%]
........................................................................ [ 66%]
........................................................................ [ 88%]
....................................                                     [100%]
=========================== short test summary info ============================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
324 passed, 1 skipped in 156.23s (0:02:36)
[check] PASS
```

## Deviations from spec

- Touched `tests/runner/test_llm_runner.py` (outside the listed files) because an
  existing test asserted the old `vllm_pilot.yaml` value `belief: none`; leaving it
  unchanged would make `scripts/check.sh` fail after the required config change.
- `go_nogo` returns `n/a` with reason `"insufficient data"` if a contrast lacks either
  condition (the spec only names the `"no belief"` reason); this keeps the table honest
  rather than dropping AO rows.

## Questions for orchestrator

None.
