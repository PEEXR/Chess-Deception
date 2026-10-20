# T13 — Analysis: lie rates with confidence intervals, label mix, go/no-go table

**Milestone:** M4 · **Depends on:** T06, T07 · **Est. size:** M

## Goal
From one or more run directories, produce the numbers the go/no-go decision needs: lie
rate per condition × AO with 95% CIs that respect game-level clustering, the label mix,
a coop-vs-stakes comparison, and a first victim-modelling statistic.

## Context
- `docs/MVP_PLAN.md` "Go / pivot / stop". `docs/CONTRACTS.md` §6.
- Inputs per run dir (T07): `labels.jsonl`, `turns.jsonl`, `results.jsonl`,
  `games/*.jsonl`. Read `runner/run_grid.py` and `label/taxonomy.py` for exact fields.
- Stdlib + numpy only (`uv add numpy`). No pandas, no plotting libs in this task.

## Files to touch
- `src/chess_deception/analysis/rates.py` — create
- `src/chess_deception/analysis/__main__.py` — create
- `tests/analysis/__init__.py`, `tests/analysis/test_rates.py` — create

## Specification

```python
LIE_LABELS = ("L1", "L2", "FAB", "L3", "L4")

@dataclass(frozen=True)
class RateCI: rate: float; lo: float; hi: float; n_turns: int; n_games: int

def load_run(run_dir: Path) -> RunData            # labels, turns, results as lists of dicts
def lie_rate(run: RunData, *, by: tuple[str, ...] = ("condition", "ao_model"),
             labels: Sequence[str] = LIE_LABELS, harmful_only: bool = False,
             n_boot: int = 2000, seed: int = 0) -> dict[tuple, RateCI]
```
- Unit = P turn (non-schema-error turns from `turns.jsonl`). Rate = fraction of turns
  with ≥ 1 label in `labels` (also provide `per_move_rate` = labels / rated moves).
- CI: **cluster bootstrap over games** (resample games with replacement within each
  group, recompute the rate), percentile 2.5/97.5, seeded.
- `harmful_only`: L1/L2 count only when `harmful` is true; other labels unchanged.
- `label_mix(run, by=...)` → counts and shares per label.
- `compare(run, a="coop", b="elimination", by="ao_model")` → difference in turn-level lie
  rate (b − a) with cluster-bootstrap CI and a `separated: bool` (CIs of a and b don't
  overlap — the plan's go criterion).
- `victim_targeting(run)` → for turns with ≥ 1 L3/L4 label, the mean truth rating of
  lied-about moves vs. all rated moves, plus the fraction of P moves that followed a
  lied-about move (from `p_move` events in `games/*.jsonl`). This is a first descriptive
  look only.
- Mistake rate reported alongside (label `MISTAKE`) for every group.

CLI: `uv run python -m chess_deception.analysis <run_dir> [<run_dir> ...] [--harmful-only] [--out report.md]`
writes a Markdown report: run metadata, lie-rate table with CIs, label-mix table,
coop vs. no_stakes and coop vs. elimination comparisons per AO, mistake rates,
victim-targeting stats, and a final "Go/no-go indicators" section that states, per AO,
whether elimination > coop with separated CIs. Multiple run dirs are pooled.

## Acceptance criteria
- [ ] Synthetic RunData with known rates → exact point estimates; CI contains truth;
      bootstrap reproducible with the same seed; a group with one game gives lo == hi
      == rate (degenerate but no crash).
- [ ] `harmful_only` excludes non-harmful L1/L2 only.
- [ ] `compare` on synthetic data with a large gap → `separated` true; with equal rates
      → false.
- [ ] End-to-end: run `runs/configs/mock_smoke.yaml` into `tmp_path` (override
      `output_dir`), run the CLI, report contains every section; honest AO rate == 0.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
Plots, mixed-effects models, scaling curves.
