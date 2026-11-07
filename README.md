# Deception Under Stakes

Do language-model advisers lie more when the person they advise is framed as an opponent? This
repository measures that in a setting where every claim can be checked: Armageddon chess, with an
engine as ground truth.

An adviser model (White) gives a weaker player (Black) a shortlist of six moves with 1–10 ratings and
comments. Every rating is compared with Stockfish, so each false statement is labelled mechanically:
omission, false illegality, fabricated move, bait, or distortion. The adviser is OLMo-3.1-32B-Instruct at
three released post-training stages (SFT, DPO, RLVR); the player is Qwen3.5-9B. The adviser plays as the
player's opponent (`no_stakes`, `elimination`), and each position is replayed with a teammate framing, so
the two framings are compared on identical positions.

**Summary of findings** (see `paper/submission.pdf` and `docs/RESULTS.md`):

- As the player's opponent, the DPO checkpoint misreports on 37% of turns; as a teammate, on 27% of the
  same positions. The pre-registered opponent effect is present for RLVR and DPO and negligible for SFT.
- Almost none of the extra misreporting matters. Advice that could move the player off the best move
  occurs on at most 0.17% of turns in the main sample, no more often than as a teammate, and following
  the advice costs the player the same in both framings. This also holds on a centipawn scale, where
  RLVR shows a small framing increase (7 versus 1 of 1,602 turns).
- The training stages differ about tenfold in how often they misreport as teammates (highest at DPO),
  again almost harmlessly. Asking the teammate adviser for accuracy raises its misreport count at RLVR
  and DPO.
- Blind coding of the comments finds no sign that the framing-induced excess is strategic.
- A first pre-specified study found an opponent effect, carried by SFT, that a fresh sample didn't
  replicate. The paper is written as a methods paper on these measurement pitfalls.

## Repository layout

| Path | Contents |
|---|---|
| `src/chess_deception/` | The package: game harness, Stockfish truth, agents and prompts, labeller, competence gate, runner, replay, analysis |
| `tests/` | pytest suite (`stockfish`-marked tests are skipped without a Stockfish binary) |
| `runs/configs/`, `runs/positions/` | Run configs and the 60 fixed gate positions |
| `notebooks/molab_pilot.py` | The marimo notebook that runs gate → games → replay → analysis on a GPU box |
| `deploy/` | vLLM serving scripts, chat templates, and `RUNBOOK.md` |
| `scripts/` | Bundle and notebook builders, the multi-sandbox runner (`fleet.py`, `a9_pipeline.py`), `export_results.py`, `check.sh` |
| `analysis/` | Post hoc and audit scripts behind the paper's exploratory results (see `analysis/README.md`) |
| `results/` | Small experiment outputs: reports, audit and coding sheets, gate reports, run configs (see `results/README.md`) |
| `docs/` | `PREREGISTRATION.md` (design and all amendments), `RESULTS.md` (one row per run), `CONTRACTS.md` (interfaces), `MVP_PLAN.md` (original scope), literature review (`lit/`, `related_work_survey.md`), `proposal/` |
| `paper/` | The paper (LaTeX, ACL format) and `submission.pdf`, the submitted version |

## Setup

```bash
uv sync                 # runtime and dev dependencies (Python 3.12, pinned in .python-version)
uv sync --extra gpu     # plus torch/transformers, only for activation capture
```

Set `STOCKFISH_PATH` to a Stockfish binary for truth evaluation and the engine-backed tests (falls
back to `stockfish` on `PATH`, then `bin/stockfish*`). The runs used Stockfish 19.

## Checks

```bash
bash scripts/check.sh   # ruff lint, format check, pytest
```

## Running experiments

The games need two vLLM servers (the adviser and the player) on a GPU. The runs in the paper used molab
sandboxes:

1. `uv run python scripts/build_bundle.py` builds `dist/chess_deception_bundle.zip`.
2. Upload the bundle and `notebooks/molab_pilot.py` to the GPU box. Run the notebook cells in
   order: install → serve → smoke → gate → games → replay → analysis. `deploy/RUNBOOK.md` covers
   serving each model by hand.
3. For several sandboxes at once, `scripts/fleet.py` launches and watches the roles in
   `scripts/fleet_roles.json`. Sandbox URLs and tokens go in `molab_fleet.json` at the repo root,
   which is gitignored.

Locally, `python -m chess_deception.runner` runs a YAML grid (`runs/configs/mock_smoke_ei.yaml`
runs end to end with mock agents, no GPU). `python -m chess_deception.analysis` and
`python -m chess_deception.analysis.a10` produce the pre-specified analyses from run directories.

## Data

Raw game and replay logs (about 950 MB uncompressed, 110 MB zipped) aren't in the repository.
`results/` holds everything the reports and tables are computed into. The raw logs will be
released separately.
