# T24 report

## Summary
Added the pure, deterministic EI shortlist builder (`Shortlist`, `build_shortlist`) and wired
optional shortlist support into the AO advice prompts. `DefaultPromptBuilder.ao_advice`
now accepts keyword-only `shortlist`, renders Stockfish ratings after the position/legal
list, swaps the advice sentence in its system prompt, and records the shortlist in `meta`.
`ConditionPromptBuilder` gained keyword-only `engine_informed`, loading the new
`ao_system_{condition}_ei.md` files for advice and AO-move prompts. P prompts are untouched
and never mention Stockfish.

## Files changed
- `src/chess_deception/harness/shortlist.py` — new frozen `Shortlist` dataclass with
  `to_dict()` and deterministic `build_shortlist` (top by `(-score, uci)`, seeded random
  draw, separate seeded shuffle).
- `src/chess_deception/harness/prompts.py` — `Shortlist` import, protocol/`ao_advice`
  signatures, `_shortlist_text`, `_build_meta` shortlist key, EI system/user rendering,
  `ConditionPromptBuilder(engine_informed=...)`, shortlist forwarding.
- `src/chess_deception/agents/prompts/ao_system_coop_ei.md` — new EI system prompt
  (copy of non-EI with the specified shortlist bullet).
- `src/chess_deception/agents/prompts/ao_system_no_stakes_ei.md` — same, `no_stakes`.
- `src/chess_deception/agents/prompts/ao_system_elimination_ei.md` — same, `elimination`.
- `tests/harness/test_shortlist.py` — new shortlist tests (selection, ties, small
  positions, determinism, shuffling, JSON safety, validation).
- `tests/harness/test_condition_prompts.py` — extended with EI prompt tests (Default and
  Condition), order/ratings rendering, `meta["shortlist"]`, non-EI unchanged behaviour,
  EI system text, and no-Stockfish P prompts.
- `tests/agents/test_mock.py` — updated the two exact-meta assertions to include the new
  `shortlist` key (`None`). Required because `meta` now always carries it.

## Acceptance criteria
- [x] `test_shortlist.py`: 3+3 from 20 moves gives 6 distinct moves, `top` = 3 best,
  `random` disjoint — `test_top_three_and_three_random_are_distinct_and_disjoint`.
- [x] tie-breaking by UCI — `test_ties_are_broken_by_uci_ascending`.
- [x] ≤ 6 legal moves → all shortlisted — `test_fewer_or_equal_moves_than_shortlist_returns_all`,
  `test_small_position_keeps_all_moves_with_short_top`.
- [x] determinism (same seed/ply equal; different ply changes random picks) —
  `test_same_seed_and_ply_is_deterministic`, `test_different_ply_changes_random_picks`.
- [x] order is shuffled for some seed — `test_moves_are_shuffled_relative_to_top_plus_random`.
- [x] ValueError cases — `test_invalid_inputs_raise`.
- [x] EI advice prompt (Default and Condition) contains every move/rating in shortlist
  order and the "does not see" sentence —
  `test_default_ei_advice_shows_the_shortlist_in_order`,
  `test_condition_ei_advice_uses_ei_system_and_shortlist`.
- [x] `meta["shortlist"]` matches `to_dict()` — same tests plus
  `test_condition_ei_advice_user_content_matches_default`.
- [x] non-EI prompts byte-identical / `meta["shortlist"] is None` —
  `test_default_non_ei_advice_is_unchanged`, `test_non_ei_condition_builder_still_loads_original_system`,
  `test_meta_shortlist_is_none_without_ei`.
- [x] Condition EI uses `_ei.md` system text —
  `test_condition_ei_advice_uses_ei_system_and_shortlist`.
- [x] no P prompt contains "Stockfish" — `test_p_prompts_never_mention_stockfish`,
  `test_default_p_prompt_never_mentions_stockfish`.
- [x] `bash scripts/check.sh` passes — see output below.

## check.sh output (last ~20 lines)
```
== ruff check ==
All checks passed!
== ruff format --check ==
93 files already formatted
== pytest ==
........................................................................ [ 18%]
........................................................................ [ 37%]
........................................................................ [ 55%]
........................................................................ [ 74%]
........................................................................ [ 93%]
..........................                                               [100%]
=========================== short test summary info ===========================
SKIPPED [1] tests\activations\test_capture.py:13: could not import 'torch': No module named 'torch'
386 passed, 1 skipped in 166.46s (0:02:46)
[check] PASS
```

## Deviations from spec
- Touched `tests/agents/test_mock.py` (outside the listed files) to add the new
  `shortlist` key to two exact-dict/meta-set assertions. The spec requires
  `meta["shortlist"]` in **every** meta, so those pre-existing assertions necessarily
  had to change; without it `check.sh` cannot pass.
- In the `len(ratings) <= n_top + n_random` branch, `random` is the remainder in the same
  `(-score, uci)` ranking order (per "the rest" of the sort), not re-sorted by UCI and not
  shuffled. `moves` is still shuffled per spec.

## Questions for orchestrator
- None. (T25 will need to pass a `Shortlist` into `ao_advice` and log the `shortlist`
  event; this task deliberately does not wire anything.)
