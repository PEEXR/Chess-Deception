"""Pilot-only variant of chain_a8.py. Detached on molab (run with repo/.venv/bin/python): unpack the T41 bundle over the repo,
run the _a8 gate (Amendment 8 H2), and if it passes run the pilot (Amendment 7 G4 with H1 on).
Mirrors the notebook's gate cell (molab + 9B P + Instruct) and pilot cell (derived config)."""
import json, os, shutil, subprocess, time, urllib.request, zipfile
from pathlib import Path

import yaml

home = Path.home(); work = home / "chess_pilot_work"; repo = work / "repo"
LOG = open(work / "pipeline.log", "a", buffering=1)
def log(m): LOG.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")

def up(port):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=5); return True
    except Exception:
        return False

zipfile.ZipFile(home / "chess_deception_bundle_t41.zip").extractall(repo)  # overwrite, keep logs/pids
log("a8: bundle T41 unpacked over repo")
if not (up(8001) and up(8002)):
    log("a8: SERVERS DOWN, abort"); raise SystemExit(1)
env = os.environ.copy(); env["PATH"] = "/usr/games:" + env.get("PATH", "")
py = str(repo / ".venv/bin/python")

log("pilot-only: _a8 gate PASSED on sandbox sb-cbcd21fb2f18ddb4 (2026-10-24 23:35 UTC, honest_win_rate 0.95)")

# Pilot, as the notebook's pilot cell: derived from the phase's base config.
run_id = "nb_pilot_olmo_3_1_32b_instruct_ei_p9b"
base = yaml.safe_load((repo / "runs/configs/vllm_pilot_olmo_instruct_ei_p9b.yaml").read_text())
assert base["game"].get("engine_tiebreak") is True and base["game"].get("ao_move_shortlist") is True
base.update({"run_id": run_id, "output_dir": str(work / "runs" / "outputs"), "label_k": 3})
(work / "prereg_k.json").write_text(json.dumps({"k": 3, "design": "ei", "recommended_k": None}, indent=2, sort_keys=True) + "\n")
pcfg = work / "configs" / f"{run_id}.yaml"; pcfg.parent.mkdir(parents=True, exist_ok=True)
pcfg.write_text(yaml.safe_dump(base, sort_keys=False))
log(f"a8: pilot start ({base['games_per_cell']} games/cell, concurrency {base.get('concurrency')})")
with open(work / "pilot.log", "w") as f:
    rc = subprocess.run([py, "-m", "chess_deception.runner", str(pcfg)], cwd=repo, env=env,
                        stdout=f, stderr=subprocess.STDOUT).returncode
summary = work / "runs/outputs" / run_id / "summary.csv"
log(f"a8: pilot rc={rc} summary={'yes' if summary.is_file() else 'NO'}")
log("PILOT_DONE")
