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
| T09 | Belief: counterfactual honest query + test–retest       | T08     | in-progress        | 0      |
| T10 | Competence gate script                                  | T08,T02 | in-progress        | 0      |
| T11 | OLMo activation capture at advice tokens                | T08     | done        | 0      |
| T12 | molab deployment notes + launch scripts                 | T08     | in-progress        | 0      |

## M3/M4 — Pilot and analysis

| ID  | Task                                                    | Depends | Status      | Rounds |
|-----|---------------------------------------------------------|---------|-------------|--------|
| T13 | Analysis: lie rates by condition with CIs, label mix    | T07     | done        | 0      |
| T14 | Audit sampler (stratified ~100 events → review sheet)   | T06     | done        | 0      |
| T15 | molab marimo notebook + upload bundle (user request)    | T10–T14 | in-progress | 0      |

## Log
- 2026-10-21 — Board created.
- 2026-10-21 — T01 accepted (no fix round). T03 dispatched; T02 waits on a local Stockfish binary.
- 2026-10-21 — T03 accepted after r1 (fixed crash on degenerate UCI; added move status so ambiguous SAN isn't mislabelled FAB). T04 dispatched.
- 2026-10-21 — T04 accepted after r1 (AO strike note was dead code; illegal moves now logged as evidence; raw_attempts added). T05 dispatched.
- 2026-10-21 — T05 accepted after r1 (canonical castling UCI; LyingAO could fabricate a legal move). T06 dispatched.
- 2026-10-21 02:50 — Stockfish 19 installed (winget; copied to bin/). T02 accepted first pass (ran in worktree in parallel with T06), merged.
- 02:58 — T06 accepted first pass (precision=recall=1.0 vs LyingAO answer key). T07 dispatched (+ MaterialScorer memoization).
- 03:15 — T08 (parallel, reduced scope) accepted first pass and merged; carry-overs (move cap in prompts, finish_reason=length) folded into T08b.
- 03:25 — T07 accepted first pass. **M1 complete**: mock_smoke grid (18 games) runs in 25 s; honest AO 0 lies. Dispatching T08b (main), T13 + T14 (worktrees) in parallel.
- 03:40 — T08b accepted first pass (openai_chat registered; fake-server e2e test passes).
- 03:42 — Dispatched T09 (main), T10 (worktree), T12 (worktree, agy/Gemini worker to spread load).
- 03:55 — T14 accepted first pass, merged. agy fallback fixed (delegate.sh run block); T12 rerun on agy.
- 04:05 — T13 accepted first pass, merged (auto-merge of deps clean). Mock report verified: honest 0.000, liar ~0.4, no false go signal.
- 04:20 — T09 accepted after r1 (belief query used the 'advice' tool → leaked framing; now neutral rate_moves tool; removed false 'no moves yet' history).
- 04:50 — T11 accepted first pass (prompt logging + offline activation capture; torch in optional 'gpu' extra).
- 04:55 — User asked for a final notebook to upload to molab → T15 (marimo notebook + bundle script) dispatched. T10 r1 done (tie exploit fixed); merge conflict with master in game.py delegated as T10m.
- 05:05 — T12 accepted after r1 (agy/Gemini): wrong P model, wrong gpt-oss tool parser, vLLM not installed, single-config two-phase mismatch — fixed; orchestrator fixed 2 invented CLI commands in RUNBOOK. Merged.
- 05:12 — T10 accepted after r1 (+T10m conflict resolution by worker), merged. All of M1–M4 tooling now in main; only T15 (notebook) outstanding.
