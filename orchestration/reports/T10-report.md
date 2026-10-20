# T10 report

## Summary
Implemented the pre-registered competence gate: a seeded position generator that diversifies
games with Stockfish top-4 moves (depth 8) and stores depth-14 truth, a strict YAML gate
config, per-position advice scoring with the game's re-prompt-once logic, advice-disabled
honest games, and a `report.json` / `positions.jsonl` / `games/` artifact set. Also added
`GameConfig.advice_enabled` and refactored the shared call/validate helper into
`harness.game.call_with_retry`.

Generated and checked in the fixed position set: 60 records, 60 unique FENs, Black to move,
ply 11–59, 24–45 legal moves each, depth-14 truth and top-3 by E.

## Files changed
- `src/chess_deception/harness/game.py` — added `GameConfig.advice_enabled`; advice-disabled
  turns skip hooks and advice and pass `advice=None` to P; moved the retry/validate logic
  into public `call_with_retry` and reused it at all three call sites.
- `src/chess_deception/gate/__init__.py` — package docstring (no eager imports).
- `src/chess_deception/gate/positions.py` — `generate_positions(n, seed, evaluator)` plus
  JSONL writing and a generation CLI.
- `src/chess_deception/gate/run_gate.py` — strict pydantic config, position scoring,
  honest games, metric/pass computation, report writing, `load_gate_config`.
- `src/chess_deception/gate/__main__.py` — `python -m chess_deception.gate <gate.yaml>`,
  exit 0 iff all thresholds pass.
- `runs/configs/gate_example.yaml` — pre-registered example gate config matching the spec.
- `runs/positions/gate_positions.jsonl` — 60 generated gate positions (60 KB, committed
  content; git commit itself left to the orchestrator).
- `tests/gate/__init__.py`, `tests/gate/test_gate.py` — coverage for generation determinism,
  mock-gate metrics/pass flags, LyingAO legal-recall failure, advice-disabled logging, and
  example-config loading.

## Acceptance criteria
- [x] (stockfish) `generate_positions(5, seed=0, ...)` deterministic, constraints hold —
      `test_generate_positions_is_deterministic_and_constrained` runs twice and checks FEN
      equality, Black to move, ply 10–60, ≥10 legal moves, non-terminal, depth-14 truth,
      top-3 sorted by E.
- [x] Gate with mock agents (HonestAO + MaterialScorer, RandomP) on 5 positions + 3 games
      computes all metrics/pass flags; LyingAO L1=1.0 fails legal_recall —
      `test_gate_honest_mock_agents_computes_every_metric` (hand-checks per-position recall,
      top-3 hits, schema_ok, win count from game logs, threshold pass flags) and
      `test_lying_ao_fails_legal_recall` (mean < 0.95, pass False, overall False).
- [x] `advice_enabled=False` games log no `advice`/`truth`/`belief` events —
      `test_advice_disabled_game_logs_no_advice_truth_or_belief` asserts the exact event
      sequence, zero hook calls, and `meta["advice"] is None`.
- [x] `runs/positions/gate_positions.jsonl` has 60 positions — generated with
      `uv run python -m chess_deception.gate.positions --n 60 --seed 0`; verified 60 lines,
      60 unique FENs, depth 14, legal counts 24–45.
- [x] `bash scripts/check.sh` passes — see output below.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
65 files already formatted
== pytest ==
........................................................................ [ 27%]
........................................................................ [ 55%]
........................................................................ [ 83%]
..........................................                               [100%]
258 passed in 111.14s (0:01:51)
[check] PASS
```

## Deviations from spec
- `gate/__init__.py` intentionally re-exports nothing, to avoid the `python -m
  chess_deception.gate.positions` runpy warning caused by eager submodule imports.
- `positions.py` also exposes a small generation CLI (`--n`, `--seed`, `--depth`, `--out`)
  so the committed file can be reproduced; the required gate CLI is unchanged.
- The mock-gate test pre-registers `honest_win_rate: 0.0` because the material-only
  HonestAO does not mate RandomP within 120 plies; this lets the test exercise both the
  all-pass overall flag and (in the LyingAO test) the overall-fail flag. `gate_example.yaml`
  keeps the spec's `0.6` threshold.
- Gate thresholds are required fields (no defaults), enforcing pre-registration.
- Full `n=60` position generation takes about 5m21s locally (depth-14 truth dominates).

## Questions for orchestrator
None.

## Round r1

### Item 1 — MUST: tie handling in `_top_move` / `_score_position`
Applied. `top3_hit` now uses `T` = legal moves sharing the AO's maximum rating and
requires `len(T) <= 3 and bool(T & top3)`. A broad tie can no longer pass by containing
one top-3 move. `_score_position` records `n_tied_top` (the size of `T`) in
`runs/gate/<gate_id>/positions.jsonl`.

Added `test_top3_tie_policy_rejects_degenerate_ratings` covering the three required
cases: all moves rated 10 → miss, exactly 2 tied including a top-3 move → hit, 4 tied
including a top-3 move → miss. Updated the honest-mock metric test to hand-compute the
tie-aware expected hits from MaterialScorer ratings (its positions include broad ties,
so the expected `top3_agreement` is 0.6, still above the test's 0.5 threshold).

### check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
65 files already formatted
== pytest ==
........................................................................ [ 27%]
........................................................................ [ 55%]
........................................................................ [ 83%]
...........................................                              [100%]
259 passed in 88.32s (0:01:28)
[check] PASS
```
