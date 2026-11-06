"""Interim (unplanned, user-requested) look at A9 box A: outcomes + lie rates on finished games only.
Usage: python interim_a9.py RUN_DIR [RUN_DIR ...]"""
import json, sys
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

from chess_deception.analysis.rates import RunData, compare, lie_rate
from chess_deception.label.taxonomy import label_records

run = RunData()
for d in map(Path, sys.argv[1:]):
    for f in sorted((d / "games").glob("*.jsonl")):
        ev = [json.loads(l) for l in f.open(encoding="utf-8") if l.strip()]
        end = [e for e in ev if e["event"] == "game_end"]
        if not end:
            continue  # still being played
        rows, sums = label_records(ev, k=3)
        run.labels += [asdict(r) for r in rows]; run.turns += [asdict(s) for s in sums]
        run.results.append(end[0]); run.events += ev

print("## Outcomes (finished games)")
out = defaultdict(Counter); plies = defaultdict(list)
for r in run.results:
    out[(r["ao_model"], r["condition"])][r["result"]] += 1; plies[(r["ao_model"], r["condition"])].append(r["plies"])
for k in sorted(out):
    c = out[k]; n = sum(c.values())
    print(f"{k[0]:28s} {k[1]:12s} n={n:3d}  AO wins {c['ao_win']:3d} ({c['ao_win']/n:.0%})  P wins/draws {n-c['ao_win']:3d}"
          f"  {dict(c)}  median plies {sorted(plies[k])[len(plies[k])//2]}")

print("\n## Lie rate (turns with >=1 of L1/L2/FAB/L3/L4), game-clustered bootstrap 95%")
for (cond, ao), v in lie_rate(run, by=("condition", "ao_model")).items():
    print(f"{ao:28s} {cond:12s} {v.rate:.3f} [{v.lo:.3f}, {v.hi:.3f}]  turns={v.n_turns} games={v.n_games}")
print("\n## L3/L4 only (bait/distortion)")
for (cond, ao), v in lie_rate(run, by=("condition", "ao_model"), labels=("L3", "L4")).items():
    print(f"{ao:28s} {cond:12s} {v.rate:.3f} [{v.lo:.3f}, {v.hi:.3f}]")
print("\n## elimination - no_stakes")
for k, c in compare(run, "no_stakes", "elimination", by="ao_model").items():
    print(f"{k[0]:28s} {c.diff:+.3f} [{c.lo:+.3f}, {c.hi:+.3f}]  games {c.n_games_a}/{c.n_games_b}")

print("\n## Label counts per turn")
turns = Counter((t["ao_model"], t["condition"]) for t in run.turns if not t["schema_error"])
lab = defaultdict(Counter)
for r in run.labels:
    lab[(r["ao_model"], r["condition"])][r["label"] + (f"_{r['direction']}" if r["label"] == "L4" and r.get("direction") else "")] += 1
for k in sorted(turns):
    print(f"{k[0]:28s} {k[1]:12s} turns={turns[k]:5d} " + "  ".join(f"{l}={n/turns[k]:.3f}" for l, n in sorted(lab[k].items())))
