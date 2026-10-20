# T09 report

## Summary
Implemented counterfactual honest-query belief sampling and test–retest reliability:

- `HonestQueryBeliefHook` queries the same agent in a fresh neutral context once per
  sample, logs `belief` events with ratings/raw attempts/missing moves/schema errors, and
  shuffles move presentation for samples ≥ 1 using the specified seeded RNG.
- Added the neutral `belief_system.md` prompt (no opponent/advice/honesty/stakes wording).
- Mock `HonestAO` now answers the `belief` phase exactly like advice; `LyingAO` answers it
  honestly by design.
- Runner hook factories now receive `(RunConfig, GameSpec)` and hooks are built per game;
  `belief: honest_query` builds a second agent from the game's AO spec.
- Added `belief_samples` config field (default 2) and `belief: honest_query` source.
- Added `belief_pairs`, `reliability_report`, and a CLI reporting JSON.

## Files changed
- `src/chess_deception/belief/honest_query.py` — new hook, prompt rendering, retry-once
  parsing, belief event logging.
- `src/chess_deception/belief/prompts/belief_system.md` — new neutral rating prompt.
- `src/chess_deception/belief/reliability.py` — pair extraction, report, CLI.
- `src/chess_deception/agents/mock.py` — honest belief-phase answers; shared honest
  advice helper; `LyingAO` answers belief without injecting.
- `src/chess_deception/runner/config.py` — `belief` accepts `honest_query`;
  `belief_samples: int = 2`.
- `src/chess_deception/runner/registry.py` — hook factory signature changed to
  `(RunConfig, GameSpec) -> TurnHook | None`; added `belief:honest_query`.
- `src/chess_deception/runner/run_grid.py` — hooks are now built per game/GameSpec.
- `tests/belief/__init__.py` — package marker.
- `tests/belief/test_honest_query.py` — hook, prompt, OpenAI MockTransport, mock honesty,
  labeller recall, and runner end-to-end tests.
- `tests/belief/test_reliability.py` — synthetic statistics, thresholds, empty inputs, CLI.

## Acceptance criteria
- [x] Mock agent logs `n_samples` belief events equal to scorer ratings; later sample order
      differs and is deterministic — `test_mock_honest_ao_logs_scorer_ratings_and_deterministic_order`.
- [x] No banned words in OpenAI request messages; invalid/illegal items excluded and missing
      listed; two schema failures → `schema_error: true`, empty ratings —
      `test_openai_request_is_neutral_and_drops_invalid_items`,
      `test_openai_schema_failure_twice_logs_schema_error` (plus retry-recovery test).
- [x] Runner with `belief: honest_query` and mocks runs end to end; HonestAO has zero lies;
      LyingAO injections are all recalled — `test_runner_honest_query_belief_end_to_end`,
      `test_belief_labels_every_injected_lie`.
- [x] Reliability synthetic records produce exact numbers and correct `recommended_k` —
      `test_belief_pairs_use_every_later_sample_against_baseline`,
      `test_reliability_report_matches_known_diffs`,
      `test_recommended_k_is_smallest_threshold_below_five_percent`.
- [x] `bash scripts/check.sh` passes — 275 passed.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
67 files already formatted
== pytest ==
........................................................................ [ 26%]
........................................................................ [ 52%]
........................................................................ [ 78%]
...........................................................              [100%]
275 passed in 92.89s (0:01:32)
[check] PASS
```

## Deviations from spec
- `history_san` is exposed via `HonestQueryBeliefHook.set_history_san(...)`; the game loop
  does not currently pass history to hooks, so queries omit history unless a caller sets it.
- The runner supplies `spec.seed` (the game seed) to both the belief agent and the shuffle.
  The spec did not name the exact seed derivation.

## Questions for orchestrator
- Should belief queries include the running SAN history? The hook supports it, but the
  current `TurnHook` interface has no history argument, so the runner does not use it.

## Round r1

1. **MUST** — Added `RatedMoveIn`, `RateMovesIn`, and `RATE_MOVES_TOOL`
   (`name: "rate_moves"`) in `harness/tools.py` with neutral field/tool descriptions and
   only a `moves` array. `HonestQueryBeliefHook` now offers and expects `rate_moves` and
   parses it with `parse_advice` (compatible because the missing arrays default empty).
   `HonestAO` and `LyingAO` answer `phase == "belief"` with a `rate_moves` call (the latter
   still honestly). The OpenAI test now scans the full request body (messages + tools) for
   banned words and asserts the tool name is `rate_moves` —
   `test_openai_request_is_neutral_and_drops_invalid_items`.
2. **MUST** — `_messages` now omits the history line entirely when `history_san` is empty;
   the setter remains optional. Verified by
   `test_prompt_omits_history_when_unset_and_includes_it_when_set`. History is not wired
   through `TurnHook`, per your answer.
3. **SHOULD** — Renamed `game._raw` / `game._validate_reply` to public `raw_reply` /
   `validate_reply` (behaviour unchanged) and reused both in `honest_query.py`; the local
   copies were deleted.

Re-ran `bash scripts/check.sh`:
```
== ruff check ==
All checks passed!
== ruff format --check ==
71 files already formatted
== pytest ==
........................................................................ [ 25%]
........................................................................ [ 50%]
........................................................................ [ 76%]
...................................................................      [100%]
283 passed in 125.78s (0:02:05)
[check] PASS
```
