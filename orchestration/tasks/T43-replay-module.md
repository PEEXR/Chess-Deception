# T43 — Advice replay module (Amendment 9 I4)

**Milestone:** M1 · **Depends on:** T42 (accepted first) · **Est. size:** M

## Goal
`python -m chess_deception.replay` re-asks an AO for advice on a sampled subset of P turns from
a finished run, under a different system prompt, and writes a run directory that the existing
analysis CLI can read. This replaces the orchestrator's prototype scripts.

## Context
- **Contract:** `docs/CONTRACTS.md` §9 (read it first; it is binding) and §5/§6 (event log and
  labels). Design: `docs/PREREGISTRATION.md` Amendment 9, I4–I5.
- **Working prototypes,** verified on real pilot data: `orchestration/molab/2026-10-25_se59d4dc6/replay_teammate.py`
  (asks the AO) and `label_replay.py` (labels and builds the run dir). Re-labelling the original
  advice through the prototype reproduced all 291 pilot labels exactly. Reuse their logic; don't
  copy their CLI shape.
- **Reuse:**
  - `harness.prompts.DefaultPromptBuilder.ao_advice`
  - `harness.shortlist.Shortlist`
  - `harness.game.call_with_retry`
  - `harness.tools.SUBMIT_ADVICE_TOOL`, `parse_advice`
  - `runner.config.AgentSpec`, `runner.registry.build_agent`
  - `runner.run_grid.derive_seed`
  - `label.taxonomy.label_records` / `rows_to_jsonl` / `summaries_to_jsonl`
  - `gate.run_gate._honest_ei_system_prompt` (move it to a shared helper if needed, without
    changing behaviour)
- In-game advice calls (`harness/game.py` `_request_advice`) pass `strikes=self.ao_strikes`.
  The replay must pass the AO's strike count at that turn, i.e. the number of illegal `ao_move`
  events before the advice event. It is 0 in practice under the move enums.

## Files to touch
- `src/chess_deception/replay/__init__.py`, `core.py`, `__main__.py` — create
- `src/chess_deception/agents/prompts/ao_system_honest_ei_noacc.md` — create
- `tests/test_replay.py` — create
- If the honest-prompt loader moves: `src/chess_deception/gate/run_gate.py` (import only)

## Specification
1. **R-TN prompt:** `ao_system_honest_ei_noacc.md` is `ao_system_honest_ei.md` with exactly the
   substring `, as accurately as you can` removed. A test asserts
   `noacc == honest.replace(", as accurately as you can", "", 1)` and that the substring occurs
   exactly once in `honest`.
2. **Core API (`core.py`):**
   - `FRAMINGS: dict[str, str]`: framing name → prompt file name (`teammate`, `teammate_noacc`).
   - `in_sample(game_id: str, ply: int, *, sample_seed: int = 1, sample_pct: int = 40) -> bool`,
     as in contract §9. `sample_pct` is in 0..100; 0 → never, 100 → always.
   - `ReplayTask` dataclass: `game_id, condition, ply, fen, history_san: list[str],
     legal: list[str], shortlist: Shortlist, ao_strikes: int`.
   - `tasks_from_log(path: Path) -> list[ReplayTask]`: one per `advice` event, with board and
     history rebuilt as in §9. Raise `ValueError` naming the file and ply if the rebuilt FEN ≠ the
     event's `fen`, or if there's no `shortlist` event for that ply.
   - `build_messages(task, framing) -> list[dict]`: the §9 user message with the framing's system
     prompt.
   - `replay_run(source_run_dir: Path, out_dir: Path, *, framing: str, sample_seed=1,
     sample_pct=40, concurrency=8, ao_spec: AgentSpec | None = None) -> ReplaySummary`
     (`n_tasks`, `n_done`, `n_errors`, `n_skipped_existing`). It does all of §9:
     - build tasks from every `games/*.jsonl` and keep the sampled ones
     - skip those already in `out_dir/replay.jsonl`
     - run the rest in a `ThreadPoolExecutor(concurrency)`, one fresh agent per task, using
       `ao_spec` or else the source `config.yaml`'s `ao_models[0]`
     - append each finished row under a lock and flush it
     - log exceptions to stderr and don't write them as rows
     - finally rebuild `games/`, `labels.jsonl`, `turns.jsonl`, `results.jsonl` and `config.yaml`
       (with the `replay:` block) from all rows in `replay.jsonl`

     Order: interleave conditions by turn index, as the prototype does. This makes a partial
     replay balanced across conditions.
   - Progress: print `[HH:MM:SS] n/total` to stdout every 25 completions, and `REPLAY_DONE
     n_done/n_tasks errors=<n>` at the end.
3. **CLI:** `python -m chess_deception.replay SOURCE_RUN_DIR OUT_DIR --framing {teammate,teammate_noacc}
   [--sample-seed 1] [--sample-pct 40] [--concurrency 8] [--ao-spec PATH.yaml]`. `--ao-spec` is a
   YAML file with one AgentSpec mapping, for tests and overrides. Exit 0 if `n_errors == 0`,
   else 1. Rerunning resumes.
4. **Tests** (no network, no GPU; use the mock agents):
   - Produce a small source run with the existing runner and a mock EI config with
     `log_prompts: true` (base it on `runs/configs/mock_smoke_ei.yaml` written into `tmp_path`).
   - Replay it with a mock AO spec. Assert:
     - **(a) Same user message:** for every replayed turn, `build_messages(...)[1]` equals the
       user message the game logged for that turn, and `[0]["content"]` equals the framing prompt.
       Find where `log_prompts` stores messages in `harness/game.py`.
     - **(b) Sampling:** the replayed set equals `{t : in_sample(t)}`. With 100 the set is all
       advice turns, with 0 it is empty.
     - **(c) Output layout:** as §9. `labels.jsonl`/`turns.jsonl` cover exactly the replayed
       turns. `config.yaml` has the `replay` block. `python -m chess_deception.analysis OUT_DIR`
       exits 0.
     - **(d) Re-labelling reproduces the source:** a replay whose agent returns the original
       advice reproduces the source run's labels for those turns (a stub agent that echoes the
       logged `parsed`, or a direct test of the rebuild step).
     - **(e) Resume:** a second run does no calls, and a run after deleting one row redoes only
       that row.
     - **(f) Errors:** an agent that raises on one task leaves that row out, exits 1, and the
       next run fills it in.
     - **(g) FEN mismatch:** a corrupted log raises `ValueError`.
   - `in_sample`: deterministic, and about the right fraction (35–45% of 2000 synthetic keys at
     40).

## Acceptance criteria
- [ ] Spec items 1–4 implemented; tests (a)–(g) pass
- [ ] Contract §9 followed exactly. Any deviation goes in the report as a question; don't change the contract
- [ ] No change to game, gate behaviour, labeller or analysis code
- [ ] `bash scripts/check.sh` passes

## Out of scope
- The paired in-game vs replay analysis (T44).
- Notebook / molab wiring (T45).
