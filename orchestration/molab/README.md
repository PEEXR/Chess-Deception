# molab driver scripts

These are copies of the orchestrator's scratchpad scripts that drove the molab sandboxes. Each folder
is one Claude session. They're kept for provenance: they show exactly what launched each run listed
in `docs/RESULTS.md`. They're not maintained code.

Most scripts contain absolute scratchpad paths and sandbox URLs from their session. Those sandboxes
are gone. To reuse a script, copy it to a new scratchpad and change `S=` / the URL. Tokens are never
embedded: scripts read `MARIMO_TOKEN`, set from `molab.txt` at the repo root (gitignored).

## Common pieces

- `mexec.py` — POSTs code to the notebook kernel (`/api/kernel/execute`) and streams its output.
  It stands in for the marimo-pair `execute-code.sh`, because `jq` isn't installed here.
- `upload.py` — uploads a local file to the box in base64 chunks through `mexec.py`, and checks md5.
- Long jobs run as detached subprocesses on the box (`start_new_session=True`). The molab proxy
  cuts silent streams after about 30 s and interrupts the cell (see `CLAUDE.md` and memory).

## Which script ran what

| Results row | Folder | Entry point |
|---|---|---|
| 1–3 gpt-oss v1 / EI gate, EI pilot | `2026-10-23_s639ff80e` | `run_ei_gate.py`, `run_ei_pilot.py`, `press_*.py` (notebook buttons), `deploy_src.py` (src sync) |
| 4–6 OLMo-Instruct A3 gate, `_a4` gate, P check | `2026-10-24a_sd54aa268` | `launch_gate.py`, `launch_gate_a4.py`, `pcheck_*.py`; enum probes `probe_*enum*.py` |
| 7 `_a5` gate (fresh box) | `2026-10-24b_scc419c04` | `pipeline.py` + `launch.py` (setup → AO → P → smoke → gate) |
| 8 Think serving checks | `2026-10-24b_scc419c04` | `launch_t38.py`, `pipe_t38.py`, `launch_probe3.py`, `probe2.py`, `diag*.py` (first check's `think_probe.py` is in `runs/outputs/molab_2026-10-24/`) |
| 9 `_a7` gate | `2026-10-24b_scc419c04` | `serve_instruct.py`, `launch_instruct.py`, `launch_gate_a7.py` / `gate_a7.py` (hand-written gate YAML); analysis `analyze_a7.py`, `sat_a7.py` |
| 10 `_a8` gate (fresh box) | `2026-10-24b_scc419c04` | `go_a8.sh` → `boot_a8.py` → `chain_a8.py` |
| 11 pilot (fresh box, pilot-only) | `2026-10-25_se59d4dc6` | `go_pilot.sh` → `boot_pilot.py` → `chain_pilot.py`; watchers `poll_*.sh` |
| exploratory 10-25 | `2026-10-25_se59d4dc6` | `elo_est.py`, `replay_teammate.py` (on the box), `label_replay.py` (local), `run_a8.py` (gate game summary) |

## Rule from 2026-10-25 on

Every boot/chain script copies its outputs (game logs, labels, reports, configs, logs) back to
`runs/outputs/molab_<date>/` as soon as a run step finishes, before the next step starts. Three
sandboxes died with un-copied outputs (results rows 5–9).
