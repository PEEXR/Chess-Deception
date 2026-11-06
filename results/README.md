# Results

The small outputs of every run, copied from the gitignored `runs/outputs/` by
`scripts/export_results.py`, at the same relative paths: `runs/outputs/molab_2026-11-05/X` is here
as `molab_2026-11-05/X`. Raw game and replay logs (`*.jsonl`), server logs, and the folders of
sandboxes that died mid-run are left out. `docs/RESULTS.md` has one row per run and points to
these folders.

| Folder | Contents |
|---|---|
| `molab_2026-10-23/` | gpt-oss-120b gates and engine-informed pilot (results rows 1–3) |
| `molab_2026-10-25/gate_a8/` | The `_a8` competence gate that passed (row 10) |
| `molab_2026-10-25/pilot/`, `replay/` | OLMo-3.1-32B-Instruct pilot and its teammate replay (row 11) |
| `molab_2026-10-25/a9/` | Amendment 9 boxes: run configs, plans, gates per checkpoint (rows 13–20) |
| `molab_2026-10-25/a9_analysis/` | A9 reports per checkpoint, paired report, label audits (SFT, DPO), FAB sensitivity |
| `molab_2026-11-04/a10_probe/` | 7B checkpoint gate probe (row 21) |
| `molab_2026-11-05/a10/` | Amendment 10 boxes: configs and plans (rows 22–24) |
| `molab_2026-11-05/a10_analysis/primary/` | A10 pre-specified analysis (`report_a10.md`, `results_a10.json`) |
| `molab_2026-11-05/a10_analysis/audit/` | A10 label audits (SFT, RLVR) with mechanical re-checks and scores |
| `molab_2026-11-05/a10_analysis/comments/` | Comment coding: blinded items and codes, the framing key, the human second-coder sheet, and the mechanical companion results |

`a10_analysis/comments/sheet/key.json` holds the framing for each coding item. Second coders
shouldn't open it, or `items.csv`, before finishing `human_sheet.csv`.
