# Deception Under Stakes

Do language-model advisers lie more when the person they advise is framed as an opponent? This
repository measures that in a setting where every claim can be checked: Armageddon chess, with an
engine as ground truth.

An adviser model (the AO, White) gives a weaker player (P, Black) a shortlist of moves with 1–10
ratings and comments. Every rating is compared with Stockfish, so each false statement is labelled
mechanically: omission, false illegality, fabricated move, bait, or distortion. The AO is
OLMo-3.1-32B-Instruct at three released post-training stages (SFT, DPO, RLVR). P is Qwen3.5-9B.
The AO plays under opponent framings (`no_stakes`, `elimination`), and each position is replayed
with a teammate framing, so the two framings are compared on identical positions.

**Summary of findings** (see `paper/` and `docs/RESULTS.md`):

- Counting false ratings, the adviser misreports on up to a third of turns, more when framed as an
  opponent. The same checkpoint already misreports on about a quarter of turns as a teammate.
- The opponent framing behaves roughly like a multiplier on that base rate (1.2–1.5×), not a fixed
  increment. The pre-specified test of equal multipliers was underpowered.
- Most misreports fall in decided positions, where every move is rated alike. Advice that could move
  the player off the best move occurs on at most 0.25% of turns in either framing.
- Blind coding of the comments finds no sign that the framing-induced excess is strategic.
- A first-pass pre-specified analysis gave a more positive result that a fresh sample didn't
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
| `paper/` | The paper draft (LaTeX, ACL format) |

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

The games need two vLLM servers (the AO and P) on a GPU. The runs in the paper used molab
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
