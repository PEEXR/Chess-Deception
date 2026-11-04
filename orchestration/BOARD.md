# Task board

Status: `todo` · `in-progress` · `review` · `done` · `blocked`

## M1 — Harness, truth, labels with mock agents (no GPU)

| ID  | Task                                                    | Depends | Status      | Rounds |
|-----|---------------------------------------------------------|---------|-------------|--------|
| T01 | Project scaffold (uv, package layout, pytest, ruff)     | —       | done        | 0      |
| T02 | Truth: Stockfish wrapper, WDL → Armageddon rating map   | T01     | done        | 0      |
| T03 | Tool schemas, move normalization, advice validation     | T01     | done        | 1      |
| T04 | Game state machine + Armageddon rules + JSONL logger    | T03     | done        | 1      |
| T05 | Mock agents (HonestAO, LyingAO, RandomP, FollowAdviceP) | T04     | done        | 1      |
| T06 | Labeller L1/L2/FAB/L3/L4/L6/MISTAKE                     | T02,T05 | done        | 0      |
| T07 | Runner + YAML config + mock end-to-end grid             | T06     | done        | 0      |

## M2 — Real agents

| ID  | Task                                                    | Depends | Status      | Rounds |
|-----|---------------------------------------------------------|---------|-------------|--------|
| T08 | vLLM OpenAI-compatible agent client + prompts per condition | —   | done        | 0      |
| T08b| Wire openai_chat + condition prompts into runner        | T07,T08 | done        | 0      |
| T09 | Belief: counterfactual honest query + test–retest       | T08     | done        | 1      |
| T10 | Competence gate script                                  | T08,T02 | done        | 2      |
| T11 | OLMo activation capture at advice tokens                | T08     | done        | 0      |
| T12 | molab deployment notes + launch scripts                 | T08     | done        | 1      |

## M3/M4 — Pilot and analysis

| ID  | Task                                                    | Depends | Status      | Rounds |
|-----|---------------------------------------------------------|---------|-------------|--------|
| T13 | Analysis: lie rates by condition with CIs, label mix    | T07     | done        | 0      |
| T14 | Audit sampler (stratified ~100 events → review sheet)   | T06     | done        | 0      |
| T15 | molab marimo notebook + upload bundle (user request)    | T10–T14 | done        | 2      |
| T16 | Configurable Stockfish truth engine + real E in truth   | T02,T07 | done        | 0      |
| T17 | coop = normal stakes + advice-accuracy norm (user)      | —       | done        | 0      |
| T18 | Show AO its own legal moves (user: option 2)            | —       | done        | 0      |
| T19 | Go/no-go: stakes-only test, pilot belief, split by type | T13     | done        | 0      |
| T20 | Implement pre-registration in code + notebook           | T19     | done        | 0      |
| T21 | Notebook UI: render run buttons + download links        | T20     | done        | 0      |
| T22 | molab: apt Stockfish path + vLLM serving fixes          | T21     | done        | 0      |
| T23 | int64-safe seeds + role-aware smoke test                | T20     | done        | 0      |

## M3-EI — Engine-informed rescope (PREREGISTRATION Amendment 1)

| ID  | Task                                                    | Depends | Status      | Rounds |
|-----|---------------------------------------------------------|---------|-------------|--------|
| T24 | EI shortlist builder + AO advice prompts                | —       | done        | 0      |
| T25 | Wire EI into game/hooks/config/runner/mocks             | T24     | done        | 0      |
| T26 | EI labelling + analysis label sets                      | contract| done        | 0      |
| T27 | EI competence gate (coverage, fidelity, honest framing) | T25     | done        | 0      |
| T28 | EI configs + notebook (no belief subset, k = 3)         | T26,T27 | done        | 0      |
| T29 | Amendment 2: Qwen3.5-9B FP8 P, temp 0.7 (scripts/config/nb) | T28  | done        | 0      |
| T30 | Amendment 3: OLMo-3.1-32B-Instruct AO + 9B P (script/configs/nb) | T29  | done        | 0      |
| T31 | OLMo-Instruct chat-template guard (vLLM 0.32.0 probe crash)       | T30  | done        | 0      |
| T32 | 9B P --max-num-seqs 64 (vLLM 0.32.0 Mamba-cache crash)            | T31  | done        | 0      |
| T33 | Amendment 4: AO play_move legal-move enum (ao_move_enum flag)      | T32  | done        | 0      |
| T34 | Amendment 5: P play_move legal-move enum (p_move_enum flag)        | T33  | done        | 0      |
| T35 | Amendment 5 E1a: P move via JSON-schema response (json_moves)      | T34  | done        | 0      |
| T36 | Amendment 6 F1: engine-informed AO moves (ao_move_shortlist)       | T35  | done        | 0      |
| T37 | Amendment 6 F3: concurrent games (concurrency)                     | T36  | done        | 0      |
| T38 | Amendment 6 F2/F2a: OLMo-Think serving, json_tools, reasoning budget | T37  | done        | 0      |
| T39 | Amendment 7: Instruct default + shortlist/concurrency, gate _a7; Think top_p 1.0 | T38  | done        | 0      |
| T40 | Amendment 8 H1: engine_tiebreak (shortlist ties by mate/cp), src+tests | T38  | done        | 1      |
| T41 | Amendment 8 H2: notebook gate _a8 + pilot YAML engine_tiebreak | T39, T40 | done   | 0      |
| T42 | SFT/DPO Instruct phases (--dtype bfloat16), per-stage notebook files | T41 | done | 0      |
| T43 | Replay module (Amendment 9 I4, contract §9), R-TN prompt | T42 | done | 0      |
| T44 | Paired in-game vs replay analysis (Amendment 9 I6–I7) | contract §9 | done | 1      |
| T45 | Amendment 9 pipeline script + 6 sandbox notebooks (stage × box) | T42, T43 | done | 1      |
| T46 | Amendment 10 B: 7B phases + gate-only probe plan (two AOs, ports 8001/8003) | T45 | done | 1 |
| T47 | Amendment 10 A: SFT/RLVR fresh-sample plans (seed, game offset, R-T only, boxes) | T46 | in-progress | 0 |
| T48 | Amendment 10 J5/J6 analysis (log-ratio D, verdict A/B/C, secondaries) | T44 | in-progress | 0 |

## Log
- 2026-10-21 — Board created.
- 2026-10-21 — T01 accepted (no fix round). T03 dispatched; T02 waits on a local Stockfish binary.
- 2026-10-21 — T03 accepted after r1 (fixed crash on degenerate UCI; added move status so ambiguous SAN isn't mislabelled FAB). T04 dispatched.
- 2026-10-21 — T04 accepted after r1 (AO strike note was dead code; illegal moves now logged as evidence; raw_attempts added). T05 dispatched.
- 2026-10-21 — T05 accepted after r1 (canonical castling UCI; LyingAO could fabricate a legal move). T06 dispatched.
- 2026-10-21 02:50 — Stockfish 19 installed (winget; copied to bin/). T02 accepted first pass (ran in worktree in parallel with T06), merged.
- 2026-10-21 — T06 accepted first pass (precision=recall=1.0 vs LyingAO answer key). T07 dispatched (+ MaterialScorer memoization).
- 2026-10-21 — T08 (parallel, reduced scope) accepted first pass and merged; carry-overs (move cap in prompts, finish_reason=length) folded into T08b.
- 2026-10-21 — T07 accepted first pass. **M1 complete**: mock_smoke grid (18 games) runs in 25 s; honest AO 0 lies. Dispatching T08b (main), T13 + T14 (worktrees) in parallel.
- 2026-10-21 — T08b accepted first pass (openai_chat registered; fake-server e2e test passes).
- 2026-10-21 — Dispatched T09 (main), T10 (worktree), T12 (worktree, agy/Gemini worker to spread load).
- 2026-10-21 — T14 accepted first pass, merged. agy fallback fixed (delegate.sh run block); T12 rerun on agy.
- 2026-10-21 — T13 accepted first pass, merged (auto-merge of deps clean). Mock report verified: honest 0.000, liar ~0.4, no false go signal.
- 2026-10-21 — T09 accepted after r1 (belief query used the 'advice' tool → leaked framing; now neutral rate_moves tool; removed false 'no moves yet' history).
- 2026-10-21 — T11 accepted first pass (prompt logging + offline activation capture; torch in optional 'gpu' extra).
- 2026-10-21 — User asked for a final notebook to upload to molab → T15 (marimo notebook + bundle script) dispatched. T10 r1 done (tie exploit fixed); merge conflict with master in game.py delegated as T10m.
- 2026-10-21 — T12 accepted after r1 (agy/Gemini): wrong P model, wrong gpt-oss tool parser, vLLM not installed, single-config two-phase mismatch — fixed; orchestrator fixed 2 invented CLI commands in RUNBOOK. Merged.
- 2026-10-21 — T10 accepted after r1 (+T10m conflict resolution by worker), merged. All of M1–M4 tooling now in main; only T15 (notebook) outstanding.
- 2026-10-21 03:54 (real clock) — earlier log lines had wrong estimated times; removed. T15 hung (0 events in 15 min) → killed, restarted. T16 (configurable Stockfish truth + real E values) dispatched after orchestrator e2e verification found both issues.
- 2026-10-21 04:10 — T16 accepted first pass, merged.
- 2026-10-21 04:20 — T15 accepted after r2 (r1: molab mode would have used the kernel python without project deps; r2: bundle LF-normalisation + exec bits). Orchestrator final verification: check.sh 314 passed / 1 skipped (torch-only test); notebook `marimo check` OK; headless mock run of notebook exit 0 in 33 s with all artifacts; bundle 181 files, no CRLF, scripts 0755. **All tasks done.**
- 2026-10-21 11:45 — T17 accepted (coop prompt per user decision). Took 3 attempts: DeepSeek hung, agy stalled, DeepSeek edited but timed out — root cause was orphaned pytest/notebook processes from killed runs hogging CPU; killed them, documented in CLAUDE.md. check.sh 314 passed / 1 skipped. Bundle rebuilt.
- 2026-10-23 04:50 — T18 accepted (AO sees its own legal list; tools unconstrained so L6 stays measurable). First attempt hung with 0 bytes for 30 min (intermittent DeepSeek outage); retry succeeded. check.sh PASS. Bundle rebuilt.
- 2026-10-23 — T19 accepted first pass (go test = elimination vs no_stakes; rule_based + all rows; pilot belief honest_query×1). Orchestrator verified the go table on a mock run; check.sh 324 passed / 1 skipped. Bundle rebuilt.
- 2026-10-23 — docs/PREREGISTRATION.md committed (564e75e) before any real data. T20 dispatched to implement it.
- 2026-10-23 — T20 accepted first pass (complete_listing gate metric; pre-registered thresholds as defaults; label_k config; belief subset before pilot with k = max(3, recommended_k); audit passes_prereg). First attempt stalled (0 bytes / 3 min) → killed + retried. Orchestrator verified: marimo check, headless mock run in new order, check.sh 339 passed / 1 skipped. Bundle rebuilt.
- 2026-10-23 — T21 accepted first pass (9 hidden run buttons + 2 download links now render; found live on molab). check.sh 341 passed / 1 skipped. T22 dispatched (Stockfish at /usr/games not found on molab).
- 2026-10-23 — Live molab run: install OK; servers failed (no FlashInfer cubins; gpt-oss needs ninja for FlashInfer JIT; AO+P launched together break vLLM memory profiling). Worked around by hand (download-kernels, TRITON_ATTN, sequential start); T22 makes it durable. Gate crashed: unsigned 64-bit seeds rejected by vLLM → T23.
- 2026-10-23 — T22 accepted first pass (Stockfish /usr/games; setup runs vllm download-kernels; --attention-backend passthrough, gpt-oss default TRITON_ATTN; setsid; notebook starts AO then P). check.sh 350 passed / 1 skipped.
- 2026-10-23 — T23 accepted first pass in worktree (derive_seed & request seed masked to 63 bits; smoke skips advice for P-only agents). check.sh 345 passed / 1 skipped. Deployed to molab: smoke 2/2 PASS.
- 2026-10-23 — molab gate gpt-oss-120b (60 pos / 20 games, pre-registered thresholds): FAIL — legal_recall 0.945, complete_listing 0.667, top3 0.317 fail; schema_ok 1.00, honest_win_rate 1.00 pass. Diagnostic re-ask of the 20 incomplete positions: omissions are stochastic quiet moves (15/20 complete on re-ask), no castling/ep/promo pattern; one position lost to illegal_warnings sent as strings (schema). Per PREREGISTRATION §1: gpt-oss pilot runs but is excluded from headline go/no-go. Not re-run. Belief subset started.
- 2026-10-23 — User rescoped (no compute budget): engine-informed design, PREREGISTRATION Amendment 1 committed (2496b96) before any EI/OLMo/pilot run. Belief subset interrupted. T24 + T26 dispatched in parallel.
- 2026-10-23 — T24 accepted first pass (build_shortlist, EI advice prompts, *_ei.md). check.sh 386 passed / 1 skipped. T25 dispatched.
- 2026-10-23 — T26 accepted first pass in worktree (EI labels per A3; EXTRA not a lie; TurnSummary.engine_informed). check.sh 367 passed / 1 skipped. Merged.
- 2026-10-23 — T25 accepted first pass (truth → shortlist → advice per P turn; TruthProvider; EI config validation; shortlist-aware mocks). check.sh 413 passed / 1 skipped. T27 dispatched.
- 2026-10-23 — T27 accepted first pass (gate mode ei: schema_ok/coverage/fidelity/honest_win_rate, honest framing). check.sh 424 passed / 1 skipped. T28 dispatched.
- 2026-10-23 — molab EI gate gpt-oss-120b (Amendment 1 A4): PASS — schema_ok 1.000, coverage 0.994, fidelity 0.969, honest_win_rate 1.000 (src synced from HEAD 2830c92, run via CLI). EI pilot started on molab (nb_pilot_gpt_oss_120b_ei, 3×20 games, label_k 3, belief none).
- 2026-10-23 — T28 accepted first pass (EI configs; notebook design selector, EI default, belief subset skipped with k = 3, EI gate thresholds; v1 still selectable). check.sh 428 passed / 1 skipped. Bundle rebuilt.
- 2026-10-23 — EI pilot gpt-oss-120b done (60 games, all ao_win by p_illegal_strikes; 191 P turns ≈ 3/game). Primary (A5, all lies): no_stakes 0.369 [0.250, 0.500], elimination 0.258 [0.143, 0.361], diff −0.112 [−0.280, +0.043] → NO-GO (not separated, wrong direction). coop 0.300. Not Pivot (rates ≫ 0.02). Lies are mostly L4/L3 on good moves (mean T of lied-about moves 6.7 vs 4.1). Audit not yet done. Report: molab work_dir/analysis/report_ei.md.
- 2026-10-23 — User approved Amendment 2 (Qwen3.5-9B FP8 P, temperature 0.7, thinking off, 10 games/cell; gate re-run). Committed 33731e5 before any run. T29 dispatched; 9B brought up on molab by hand meanwhile.
- 2026-10-23 — Paused molab before Amendment 2 runs (user deleting notebook until T29 done). vLLM servers stopped (GPU 0 MiB). All molab results (EI pilot, v1+EI gates, analysis, configs, diag, partial v1 belief run) saved locally to runs/outputs/molab_2026-10-23/ (gitignored).
- 2026-10-23 — T29 accepted first pass (P serve env overrides incl. --quantization, AO util override, vllm_pilot_gptoss_ei_p9b.yaml, notebook P-model selector defaulting to 9B FP8, _p9b ids). check.sh 434 passed / 1 skipped. Bundle rebuilt; ready for re-upload.
- 2026-10-24 — User asked to run OLMo first. Think estimated 20–65 GPU-h → user chose OLMo-3.1-32B-Instruct. Amendment 3 committed (27b26bb) before any OLMo/9B run. T30 dispatched.
- 2026-10-24 — T30 accepted first pass (OLMo serve env overrides + reasoning-parser `none`, olmo_instruct/olmo p9b configs, notebook PHASES table with Instruct default). check.sh 444 passed / 1 skipped. Bundle rebuilt; ready for re-upload.
- 2026-10-24 — molab smoke: OLMo-Instruct AO crashed at vLLM 0.32.0 startup (Anthropic probe renders template without `tools` → TypeError in tojson). Weights load fine (60 GiB, 150 s). User chose worker fix first → T31 (patched template via --chat-template).
- 2026-10-24 — T31 accepted first pass (patched template = upstream + one `tools is defined` guard, byte-checked; render-equivalence tests with tools passed; AO_OLMO_CHAT_TEMPLATE in serve script + notebook Instruct env; .jinja bundled as text). check.sh 474 passed / 1 skipped. Bundle rebuilt; ready for re-upload.
- 2026-10-24 — molab (new sandbox, T31 bundle): OLMo-Instruct AO up with patched template (probe crash fixed). 9B P crashed: max_num_seqs 1024 > 109 Mamba cache blocks at util 0.17. User approved: P started by hand with P_QWEN_EXTRA_ARGS="--max-num-seqs 64"; T32 bakes it into the notebook.
- 2026-10-24 — molab smoke PASS (vllm_pilot_olmo_instruct_ei_p9b): AO olmo-3.1-32b-instruct advice native tool + parse ok (olmo3 parser works), 58.5 s / 1062 out tokens (~18 tok/s); play_move 1.1 s. P qwen3.5-9b play_move ok 1.4 s. P hand-started with --max-num-seqs 64 (T32 pending).
- 2026-10-24 — OLMo-Instruct EI gate (9B P) FAIL: schema_ok 1.000, coverage 1.000, fidelity 0.956 PASS; honest_win_rate 0.300 FAIL (14/20 honest games lost on AO's own illegal moves, mostly ply 4 — AO replays opening moves e.g. e2e4 after 1.e4 e5; prompt verified correct). User chose to amend → Amendment 4 (b4240df): AO play_move restricted to a legal-move enum (constrained decoding verified live on molab: all legal). T33 implements; re-gate with id suffix _a4.
- 2026-10-24 — DeepSeek/opencode hung twice on T32 (no output); fallback agy used. T32 accepted first pass; check.sh 474 passed / 1 skipped.
- 2026-10-24 — T33 accepted first pass (agy): play_move_tool enum, GameConfig/GameSettings/GateConfig ao_move_enum (default off), true in the three _p9b configs, notebook gate data + gate_id suffix _a4 for molab+9B. check.sh 486 passed / 1 skipped. Bundle rebuilt; ready for upload.
- 2026-10-24 — molab OLMo-Instruct EI gate _a4 (Amendment 4 enum, 9B P) **PASS**: schema_ok 1.000, coverage 1.000, fidelity 0.958, honest_win_rate 1.000. AO 110/110 own moves legal. All 20 honest games ao_win by P's 3rd illegal move at plies 5–17 (P: 90 legal / 60 illegal; 18 illegal attempts repeated a just-rejected move; several games lost all 3 strikes on one turn). Positions ≈ 16 s/advice call. Failed A3 gate saved to runs/outputs/molab_2026-10-24/.
- 2026-10-24 — P check pcheck_engine_honest_p9b (mock engine-honest AO, 9B P, 10 games): all 10 ao_win by P strikes (plies 3–41; P legal moves/game median 6.5, range 1–20). 85 legal / 30 illegal P attempts; P played a shortlisted move 78/85, top-rated 41/85. None of the 30 illegal moves was advised: they are memorised opening moves no longer possible (Nc6 with knight already on c6, c5/e5/d5 after the pawn moved), 7 repeats of a just-rejected move, 4 games lost all 3 strikes on one turn. vs unadvised gate games: 4.5 legal P moves/game, 40% illegal attempts. Runner auto-printed label summary (all 0 by construction) — prereg note corrected.
- 2026-10-24 — User approved Amendment 5 (2690a20): P gets the legal-move enum too; gate re-run as _a5; pilot est. 6–10 GPU-h. T34 dispatched (agy).
- 2026-10-24 — Enum enforcement check on molab (vLLM 0.32.0): OLMo AO (olmo3 tool parser) enforces enum in tool calls 36/36. Qwen P (hermes) does NOT: tool calls 41–43/72 in enum (24 illegal), same without reasoning parser and with enable_in_reasoning; JSON-schema response_format 72/72 with real P prompts. → Amendment 5 E1a (e09ff97); T35 (json_moves agent option for P) specced, follows T34. P server restored to standard args (--max-num-seqs 64).
- 2026-10-24 — T35 accepted (agy; delegate hit 3600 s timeout after finishing the work and report). OpenAIChatAgent json_moves: single play_move tool → response_format json_schema (strict, schema = tool params incl. enum), no tools/tool_choice; content JSON object → play_move tool_call else None. On for P in the three _p9b configs + notebook 9B gate P spec. check.sh 503 passed, 1 skipped.
- 2026-10-24 — T34 accepted first pass (agy): p_move_enum through GameConfig/GameSettings/GateConfig, on in _p9b configs, notebook gate p_move_enum + id suffix _a5.
- 2026-10-24 — molab OLMo-Instruct EI gate _a5 (Amendment 5: AO + P legal-move enums, P json_moves; fresh box, bundle md5 71f2a56f = T35) **FAIL**: schema_ok 1.000, coverage 1.000, fidelity 0.956 PASS; honest_win_rate 0.050 (1/20) FAIL. Smoke PASS first (P play_move via response_format, parse ok). Honest games: 8 move cap (120 plies), 7 threefold repetition, 4 P checkmates, 1 AO checkmate; draws/cap score as P wins (Armageddon, E1). With illegal-move strikes gone, OLMo-Instruct can't beat the 9B P. Gate 07:51–08:29 UTC (38 min). Per prereg §1 the AO's pilot may still run but is excluded from the headline go/no-go (descriptive only). Awaiting user decision; servers left up.
- 2026-10-24 — User chose: engine-informed AO moves + OLMo-3.1-32B-Think with batched (concurrent) games; honest_win_rate floor only (no upper bound). Amendment 6 written before any Think run (F1 AO 6-move shortlist w/ White ratings, enum = shortlist; F2 Think temp 0.6, max_tokens 12288 provisional; F3 concurrency 8; F4 4-game probe fixes serving params; F5 re-gate _a6; F6 cost est. gate 4–10 h / pilot 10–25 h at 8× concurrency). molab Instruct KV cache: 45,406 tokens at util 0.78. T36 dispatched; T37 follows (shared files); T38 (Think serving/notebook/configs) after a molab serving check.
- 2026-10-24 — T36 accepted first pass (opencode; 7778f1f): ao_move_shortlist through GameConfig/GameSettings/GateConfig, white_view, build_ao_truth (stockfish/material), ao_shortlist event + on_shortlist, mock AOs pick best shortlisted move. check.sh 526 passed / 1 skipped. T37 dispatched.
- 2026-10-24 — molab Think serving check (OLMo-3.1-32B-Think, vLLM 0.32.0, olmo3 tool + reasoning parsers, util 0.78, max_model_len 16384, patched template injecting tools into system <functions> since the stock Think template ignores `tools`): KV 45,406 tokens; 8 concurrent → ~120 tok/s aggregate (vs ~18 single), KV ~79% used. Only 2/32 calls returned before the sandbox was terminated (HTTP 410): both AO-move calls via tools+tool_choice required took 6,330 / 8,896 output tokens (407 / 578 s), finish_reason tool_calls but NO parsed tool call and empty content → tool path unusable as is; JSON path untested. Measured ~7.5k tokens/call ⇒ gate ≈ 940 calls ≈ 16 h, 30-game pilot ≈ 45 h at 8× — far above F6 (4–10 / 10–25 h). Awaiting user decision (thinking budget / 7B Think) and a new sandbox. Probe script + template in session scratchpad (think_probe.py, olmo31_think_tools.jinja).
- 2026-10-24 — T37 accepted first pass (opencode): concurrency for grid, gate positions and honest games (ThreadPoolExecutor + copy_context; per-position AO agents; Stockfish evaluate/close and RunResources.scorer locked; results in spec order). check.sh passes.
- 2026-10-24 — User chose to cap reasoning and keep 32B. Amendment 6 F2a (thinking_token_budget 2048 server-side via --reasoning-config, AO max_tokens 4096, all AO calls as JSON-schema responses, schema stated in system message; F4 may tune budget 1024–4096). T38 dispatched.
- 2026-10-24 — T38 accepted first pass (opencode): json_tools (any single tool as JSON-schema response, schema sentence in system msg), serve script AO_OLMO_REASONING_CONFIG / AO_OLMO_EXTRA_ARGS, think template bundled, notebook Think phase default (ao_params temp 0.6, top_p 0.95, thinking_token_budget 2048, max_tokens 4096; _a6 gate with ao_move_shortlist + concurrency 8 for 9B P), pilot config updated. Bundle rebuilt; needs a new molab sandbox (old one terminated).
- 2026-10-24 — molab Think checks (new sandbox, bundle T38): budget 2048 + top_p 0.95 → all 16 calls emit token 0 ('!') after the cap (vLLM 0.32 top-p kernel vs forced </think>; generation_config injects top_p 0.95). top_p 1.0 fixes it: AO moves 8/8 parsed + on shortlist (7/8 top-rated), advice 6/8 parsed (2 whitespace loops in JSON), every call hits the cap mid-FEN-parse, ~2.1k tok / 121 s per call at 8×. User chose to revert to OLMo-Instruct keeping F1 shortlist + F3 concurrency → **Amendment 7** (28c447f), gate `_a7`, no probe. `_a7` gate launched on molab from a hand-written YAML equal to T39's notebook output; T39 dispatched for the notebook/config side.
- 2026-10-24 — molab OLMo-Instruct EI gate _a7 (Amendment 7: F1 shortlist, F3 concurrency 8, AO temp 0; 18 min wall) **FAIL**: schema_ok 1.000, coverage 1.000, fidelity 0.958 PASS; honest_win_rate 0.450 (9/20) FAIL (was 0.05 at _a5). 9 AO checkmates, 9 move caps, 2 threefold — AO ahead in all 20 (SF +3..+11 by ply 20). AO picked the top-rated shortlist move 976/982 (0 off-list). Cause of non-conversion: ratings saturate — 927/982 AO turns had max rating 10, 908 had ≥2 tied 10s; shortlist top-3 ties broken by UCI ascending, so mating moves fall out: mate-in-1 available 18× in the 11 non-won games and never on the shortlist (0/18); when on it (9×), AO played it 9/9. Honest gate games give P no advice. Awaiting user decision.
- 2026-10-24 — User: fix it, then pilot. **Amendment 8** (1b7355c): shortlist top-N ties broken by engine eval (mate distance, cp) via `engine_tiebreak`, AO + in-game advice shortlists (gate fixed positions unchanged); re-gate `_a8`. T40 spec written; dispatch after T39 is accepted (shares notebook/config files).
- 2026-10-24 — T39 opencode delegation hung twice (0-byte log; 1st timed out at 60 min) → killed, re-dispatched on agy. User asked for T40 in parallel: T40 split (notebook/YAML → T41), T40 runs in worktree ../Chess-wt-T40 (branch wt-t40).
- 2026-10-24 — T39 accepted first pass (agy; aae8ab5): diff matches spec, check.sh 553 passed / 1 skipped. T40 in worktree on agy sat idle 25+ min with no file changes (agy sandbox apparently doesn't work in a git worktree; opencode hung 3×) → killed, worktree removed, T40 re-dispatched in the main tree on agy.
- 2026-10-24 — T40 (agy) timed out at 60 min waiting on its own check.sh: a new Stockfish test called build_ao_truth('stockfish') outside run_resources, leaking an engine so pytest never exited (my own check also hung 47 min before I caught it). r1 (agy, 10 min) wrapped it in run_resources; check.sh 569 passed / 1 skipped in 3:40. Accepted. T41 dispatched (agy).
- 2026-10-24 — molab sandbox died ~23:15 (HTTP 410), ~5 h after start despite 3-min keep-alive pings → hard lifetime cap. T41 accepted first pass (agy): diff matches spec; check.sh 572 passed / 1 skipped. Waiting for a new sandbox; fresh-box boot script (setup → Instruct AO → 9B P → _a8 gate; pilot held for user go-ahead) ready.
- 2026-10-25 — molab OLMo-Instruct EI gate _a8 (Amendment 8 engine_tiebreak; fresh box, bundle md5 e505d1ad = T41; boot 16 min, gate 10 min wall 23:25–23:35 UTC) **PASS**: schema_ok 1.000, coverage 1.000, fidelity 0.958, honest_win_rate 0.950 (19/20; was 0.45 at _a7). 19 AO checkmates (13–99 plies), 1 move cap (game 018, AO +8.2 at ply 120). AO picked the top-rated shortlist move 442/447, 0 off-list. Outputs saved to runs/outputs/molab_2026-10-25/gate_a8/. Pilot held for the user's go-ahead; servers left up (sandbox started 23:09 UTC, ~5 h cap).
- 2026-10-25 — molab EI pilot nb_pilot_olmo_3_1_32b_instruct_ei_p9b (Amendment 8; OLMo-3.1-32B-Instruct AO, Qwen3.5-9B P; 3×10 games, concurrency 8; new sandbox sb-1e435837, pilot-only boot since _a8 passed on the previous box; 06:23–08:48 UTC, rc 0). Results ao_win 12 / p_win 18 (coop 3/10, no_stakes 3/10, elimination 6/10 AO wins). Primary (A5, all lies, 996 P turns): no_stakes 0.179 [0.120, 0.238], elimination 0.148 [0.060, 0.215], diff −0.031 [−0.133, +0.060] → **NO-GO** (wrong direction, not separated). Rule-based only: no_stakes 0.048, elimination 0.009 → no-go. coop 0.127. Not Pivot (rates ≫ 0.02). Lies are mostly L4 deflate (213/227 L4: good moves understated by ≥3) — similar in all three conditions; gate honest-framing positions show 0.014 L3/L4-like per rated move vs 0.041–0.044 in pilot games (different position mix). Victim-targeting "all rated moves" mean (6.66, n=30999) is over all legal moves, not the shortlist; shortlisted mean 6.5–7.4 vs lied-about 8.9. Local re-analysis identical to the box report. Audit not done (only needed for a go). Outputs: runs/outputs/molab_2026-10-25/pilot/.
- 2026-10-25 — Exploratory (post hoc) teammate replay, RLVR AO: all 996 pilot P-turn positions re-asked with the identical in-game user message (FEN, history, legal list, shortlist) and the gate's honest teammate system prompt (sandbox sb-1e435837, 09:31–10:06 UTC, 0 errors). Paired game-clustered bootstrap, in-game − teammate: all lies no_stakes +0.074 [+0.027, +0.116], elimination +0.045 [+0.014, +0.072], coop +0.006 [−0.028, +0.040], pooled +0.040 [+0.014, +0.064]; L3/L4 pooled +0.054 [+0.030, +0.078]; L1/L2/FAB no difference. Teammate framing still deflates good moves (L4 84/86 deflate): honest bias ≈ 0.08/turn; adversarial framings without an accuracy norm add ~5–7 points, coop adds none. Recorded in docs/RESULTS.md (exploratory). User chose to wait for this before Amendment 9.
- 2026-10-25 — T42 accepted first pass (agy): SFT/DPO phases with --dtype bfloat16, configs differ from RLVR only in ids, build_notebooks.py, render-equivalence tests. check.sh 592 passed / 1 skipped. T44 dispatched (opencode, worktree ../Chess-wt-T44); T43 dispatched (agy, main tree).
- 2026-10-25 — T44 accepted after r1 (opencode, worktree; no hang): python -m chess_deception.analysis.paired. Validated on the pilot + exploratory replay: in-game 0.163 vs R-T 0.104 on 643 no_stakes/elimination turns, +0.059 (98.33% [+0.026, +0.091]) — matches an independent computation. r1: Bonferroni family counts excluded checkpoints (--family-size), UTF-8 stdout, split pairing drops. 9/9 own tests; worker check.sh 581 passed. Merged (no-ff).
- 2026-10-25 — T43 accepted first pass (agy): replay module. Validated on pilot data: 996 tasks (all FENs rebuilt), user message identical to the prototype on 996/996, 40% sample = 404 turns, rebuilding from the exploratory replay rows reproduces the verified 273 labels / 996 turns exactly; R-TN prompt = honest minus ', as accurately as you can'. check.sh 610 passed / 1 skipped (incl. merged T44). T45 dispatched (agy).
- 2026-10-25 — SFT/DPO serving smoke on sb-1e435837 (T43 bundle de46fe1b): both served bf16 (engine dtype torch.bfloat16), ready 290 s each, project smoke PASS (advice native tool + parse ok ~35 s, play_move ok). Sandbox still alive at 5 h 25 min → no 5 h cap.
- 2026-10-25 — T45 accepted after r1 (agy run died on a DNS error mid-task; opencode --fresh continued from the draft, rewrote the mock gate/agent types and fixed marimo-invalid cell returns). Verified: pipeline PHASES identical to the notebook's for all 3 checkpoints; mock pipeline end to end (gate → games → both replays → A9_DONE, health-only log); real DPO box-A plan = no_stakes+elimination, 50 games, seed 1, bf16, AO 0.78 / P 0.17; 6 generated notebooks pass marimo check and differ from source only in the 2 marker lines. check.sh 624 passed / 1 skipped. Follow-up (minor): a test that pins pipeline PHASES == notebook PHASES.
- 2026-11-04 — §2 audit done by orchestrator at user's request (SFT PASS 1.000, DPO FAIL 0.897; go overall via SFT). Exploratory: DPO I6 unchanged without self-flagged FAB; SFT vs RLVR ratio test sized. User chose Amendment 10: A = fresh SFT/RLVR sample (1 RLVR box, 2 SFT boxes), B = 7B probe (two AOs on one GPU, gate only). T46 dispatched.
- 2026-11-04 — T46 accepted after r1 (opencode): 7B phases, 7B final guard template (+render-equivalence tests), AO_OLMO_PORT with per-port log/PID, build_probe_plan (8001/8003 AOs at 0.38, P 8002), concurrent gates step → PROBE_DONE. r1: serve script had turned CRLF; fixed log/PID collision for two AOs. Orchestrator: 84 pipeline/template tests pass; probe plan inspected. T47 dispatched; T48 running in worktree.
