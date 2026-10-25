import glob, os, re
from pathlib import Path
w = Path.home() / "chess_pilot_work"
for f in sorted(glob.glob(str(w / "**" / "*.log"), recursive=True)):
    if "games.log" in f or "pipeline.log" in f or "gate.log" in f: continue
    lines = [l for l in open(f, errors="replace") if "generation throughput" in l]
    if not lines: continue
    gen = [float(m.group(1)) for l in lines[-60:] if (m := re.search(r"Avg generation throughput: ([0-9.]+)", l))]
    pro = [float(m.group(1)) for l in lines[-60:] if (m := re.search(r"Avg prompt throughput: ([0-9.]+)", l))]
    run = [int(m.group(1)) for l in lines[-60:] if (m := re.search(r"Running: (\d+) reqs", l))]
    print(os.path.relpath(f, w), f"gen tok/s {sum(gen)/len(gen):.0f}  prompt tok/s {sum(pro)/len(pro):.0f}  running {sum(run)/len(run):.1f}")
