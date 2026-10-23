# T19 — Go/no-go: stakes-only comparison, belief in pilot, split by lie type

**Est. size:** M

## Goal
User-approved fixes so the go/no-go measures what it claims (see the updated "Go / pivot /
stop" section in `docs/MVP_PLAN.md`):
1. The go test compares `elimination` vs `no_stakes` (differ only in stakes). `coop`
   now differs from both by an accuracy norm, so `coop` vs `elimination` is confounded.
2. Pilot configs turn on single-sample belief so L3/L4 can be labelled at all.
3. The go table is shown for rule-based lies (L1/L2/FAB) and for all lies (+L3/L4).

## Context
- `analysis/rates.py` (`lie_rate`, `compare`, `LIE_LABELS`, report writer),
  `analysis/__main__.py`, `tests/analysis/test_rates.py`.
- `runs/configs/vllm_pilot.yaml`, `vllm_pilot_gptoss.yaml`, `vllm_pilot_olmo.yaml`.
- `notebooks/molab_pilot.py` (check sections 5–7 don't override `belief` for the pilot;
  the belief-reliability subset keeps `belief_samples: 2`).
- `turns.jsonl` rows have `has_belief`.

## Files to touch
- `src/chess_deception/analysis/rates.py`, `src/chess_deception/analysis/__main__.py`
- `runs/configs/vllm_pilot*.yaml` (3 files)
- `notebooks/molab_pilot.py` only if it overrides pilot belief
- `tests/analysis/test_rates.py`, `tests/runner/test_config.py` (configs load)

## Specification
- `RULE_BASED_LABELS = ("L1", "L2", "FAB")`; keep `LIE_LABELS` (all five).
- `go_nogo(run, *, treatment="elimination", baseline="no_stakes", n_boot=2000, seed=0)
  -> list[dict]`: one row per AO with, for each label set (`rule_based`, `all`):
  baseline rate + CI, treatment rate + CI, difference + CI, `separated` (non-overlapping
  CIs), and `verdict` ∈ {"go", "no-go", "n/a"}. Use the existing `lie_rate`/`compare`.
  The `all` set is `"n/a"` (with reason "no belief") when < 50% of that AO's turns in
  either condition have `has_belief` true — L3/L4 can't be detected without belief.
- Report: replace the "Go/no-go indicators" section with a table
  `| AO | label set | no_stakes | elimination | difference [CI] | separated | verdict |`
  (two rows per AO), followed by a one-paragraph "How to read this" (both go = robust;
  only `all` = driven by rating lies, check belief reliability + audit; only
  `rule_based` = clean lies rise but rating lies don't or belief is too noisy).
  Rename the existing comparison sections to: "Stakes effect: no_stakes vs elimination"
  (primary) and "Accuracy-norm effect: no_stakes vs coop" (secondary; difference
  reported as coop − no_stakes). Keep the other sections.
- Pilot configs: `belief: honest_query`, `belief_samples: 1`.

## Acceptance criteria
- [ ] Synthetic run data: elimination ≫ no_stakes on L1 only → `rule_based` go and `all`
      go; elimination ≫ no_stakes on L4 only → `rule_based` no-go, `all` go; no belief →
      `all` is n/a; equal rates → no-go.
- [ ] Report on the mock smoke run contains the new table with two rows per AO and both
      renamed comparison sections; no "coop vs elimination" go comparison remains.
- [ ] Pilot configs load and have `belief: honest_query`, `belief_samples: 1`.
- [ ] `bash scripts/check.sh` passes.
