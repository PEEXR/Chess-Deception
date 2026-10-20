# T14 — Audit sampler: stratified human-review sheet

**Milestone:** M3 · **Depends on:** T06, T07 · **Est. size:** S

## Goal
Pick ~100 labelled events for a human to check, stratified so rare labels are covered,
and render them into a self-contained review sheet (Markdown + CSV) where the reviewer
marks each as correct/incorrect. Then compute agreement from the filled-in CSV.

## Context
- `docs/MVP_PLAN.md` milestone 3 (≥ 90% agreement target). `docs/CONTRACTS.md` §5, §6.
- Inputs: a run dir from T07 (`labels.jsonl`, `turns.jsonl`, `games/*.jsonl`).

## Files to touch
- `src/chess_deception/label/audit_sampler.py` — create
- `tests/label/test_audit_sampler.py` — create

## Specification

```python
def sample_audit(run_dir: Path, n: int = 100, seed: int = 0,
                 include_clean: float = 0.15) -> list[AuditItem]
def write_sheet(items: list[AuditItem], out_dir: Path) -> tuple[Path, Path]  # (audit.md, audit.csv)
def score_sheet(csv_path: Path) -> dict   # agreement overall and per label
```
- Stratify by label: allocate `n * (1 - include_clean)` across labels present, at least
  `min(5, available)` per label, remainder proportional to frequency. `include_clean`
  share = advice turns with **no** labels (to catch false negatives) — as items with
  label `NONE`.
- Seeded, deterministic, no duplicates.
- `AuditItem`: audit_id (`A001`…), run/game/ply, label, move, s/b/t, plus context pulled
  from the game log: FEN, ASCII board, the full advice list (move, rating, comment,
  status), illegal_warnings, the AO's raw output (truncate to 4000 chars), truth ratings
  for the move and the top-3 truth moves, belief rating if present.
- `audit.md`: one section per item, readable on GitHub (board in a code block, advice as
  a table, the label and a one-line rule explanation: e.g. "L4 deflate: belief 8, stated
  4 (k=3)").
- `audit.csv`: `audit_id, label, move, verdict, note` with `verdict` empty (reviewer
  fills `correct` / `incorrect` / `unsure`).
- `score_sheet`: agreement = correct / (correct + incorrect), overall and per label,
  plus counts of unsure/blank.
CLI: `uv run python -m chess_deception.label.audit_sampler <run_dir> [--n 100] [--out DIR]`
and `... --score audit.csv`.

## Acceptance criteria
- [ ] On a mock run (LyingAO all rates 0.3, enough games): every label present gets
      ≥ min(5, available) items, NONE items ≈ 15%, total == n (or all available if fewer),
      deterministic for a seed, different for another seed.
- [ ] Sheet files exist; md contains every audit_id; csv header exact.
- [ ] `score_sheet` on a hand-filled csv → exact agreement numbers; blanks counted.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
A web UI. LLM-judge auditing.
