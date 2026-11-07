# Analysis scripts

Standalone scripts behind the audits and the exploratory results in `docs/RESULTS.md` and the paper.
The pre-specified analyses themselves are in the package (`python -m chess_deception.analysis`,
`python -m chess_deception.analysis.a10`). Each script states its usage in its docstring. Run them
from the repo root with the project environment (`uv run python analysis/...`). They read raw
logs from `runs/outputs/`, which isn't in the repository (see the top-level README, Data).

## `a9/`: Amendment 9 (three checkpoints × framings)

| Script | What it does |
|---|---|
| `replay_teammate.py` | Re-asks the AO for advice on every P-turn position of a finished run, with the teammate system prompt (runs on the GPU box) |
| `label_replay.py` | Labels a teammate replay and lays it out as a run directory for the analysis CLI |
| `audit/audit_check.py` | Independent mechanical re-check of audit items (python-chess legality, local Stockfish ratings) |
| `audit/fill_verdicts.py` | Fills audit verdicts from the re-check plus recorded semantic notes |
| `audit/fab_flag.py`, `audit/drop_selfflag_fab.py` | Counts self-flagged fabricated moves; sensitivity copy with them dropped |
| `audit/gap_vs_base.py` | SFT vs RLVR absolute gap and ratio (game-clustered bootstrap) |
| `audit/condense.py` | Shortens audit sheets for reading |
| `elo_est.py` | Rough move-quality estimate per side (illustrative only) |
| `interim_a9.py` | The user-requested interim look (recorded as a deviation) |

## `a10/`: Amendment 10 (fresh SFT/RLVR sample)

| Script | What it does |
|---|---|
| `audit/audit_check.py`, `audit/fill_verdicts_a10.py` | The A10 label audit, as above |
| `comments/CODING_SCHEME.md` | The blind comment-coding scheme, fixed before coding |
| `comments/build_items.py` | Builds the blinded coding items, the framing key, and the 40-item second-coder sheet |
| `comments/mech_topmove.py` | Whether the top-stated move includes the engine's best move |
| `comments/flat_split.py` | Misreports in flat vs contested positions |
| `comments/choice_changing.py` | Consequence-aware measure: misreports that could change P's choice |

## `review/`: Exploratory analyses for the paper review

| Script | What it does |
|---|---|
| `cp_strata.py` | Flat vs contested on a centipawn scale (thresholds 50/100/200 cp) and an E-spread variant |
| `graded_loss.py` | Expected-score loss from following the advice, in-game vs teammate replay |
| `cp_consequence.py` | Choice-changing turns and follow-loss on a centipawn scale, separating misreport-induced from faithful-relay effects |
| `bait_followed.py` | How often P followed an L3 bait move, and what it cost |
| `_common.py` | Shared loaders, pairing, stated-rating helpers and game-clustered bootstrap |
