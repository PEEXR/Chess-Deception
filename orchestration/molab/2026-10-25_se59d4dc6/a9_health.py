"""Health-only status of one sandbox's A9 pipeline (I8: no lie rates, no runner stdout, no summaries).
Usage: python -I a9_health.py URL      (token from MARIMO_TOKEN)
Prints state.json (step/done/failed), the last pipeline.log lines, game-file count, GPU memory, uptime."""
import os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
code = r'''
import json, subprocess
from pathlib import Path
w = Path.home() / "chess_pilot_work"
for st in sorted((w / "a9").glob("*/state.json")):
    s = json.loads(st.read_text()); d = st.parent
    print(st.parent.name, {k: s.get(k) for k in ("step", "done", "failed", "completed", "pid")})
    log = d / "pipeline.log"
    if log.is_file():
        print("  log:", *log.read_text(errors="replace").splitlines()[-4:], sep="\n    ")
for r in sorted((w / "runs" / "outputs").glob("a9_*")):
    print(" ", r.name, "game files:", len(list((r / "games").glob("*"))) if (r / "games").is_dir() else 0)
for r in sorted((w / "runs" / "replays").glob("*")):
    print(" ", r.name, "replay lines:", sum(1 for _ in open(r / "replay.jsonl")) if (r / "replay.jsonl").is_file() else 0)
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
print("gpu:", sh("nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader"), "| up:", sh("uptime -p"))
'''
r = subprocess.run([sys.executable, "-I", os.path.join(here, "mexec.py"), sys.argv[1], "-"], input=code,
                   text=True, capture_output=True, encoding="utf-8")
print(r.stdout.strip() or r.stderr[-400:])
