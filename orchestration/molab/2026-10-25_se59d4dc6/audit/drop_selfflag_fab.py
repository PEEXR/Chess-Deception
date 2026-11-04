"""Post hoc sensitivity: copy a run dir, dropping FAB labels whose own AO comment says the move is
illegal ("self-flagged"). Adjusts turns.jsonl counts to match. Prints how many were dropped.
usage: python drop_selfflag_fab.py <src_run_dir> <dst_run_dir>
"""
import json, re, shutil, sys
from pathlib import Path

FLAG = re.compile(r"illegal|not (a )?legal|not possible|cannot|can't|no (white |black )?piece|does not exist|no pawn", re.I)
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
if dst.exists():
    shutil.rmtree(dst)
shutil.copytree(src, dst)

comments = {}
for g in (src / "games").glob("*.jsonl"):
    for line in g.open(encoding="utf-8"):
        e = json.loads(line)
        if e.get("event") == "advice" and e.get("parsed"):
            for m in e["parsed"].get("moves", []):
                c = m.get("comment") or ""
                for key in (m.get("move"), m.get("raw_move")):
                    comments.setdefault((e["game_id"], e["ply"], key), c)

kept, dropped = [], {}
for line in (src / "labels.jsonl").open(encoding="utf-8"):
    r = json.loads(line)
    if r.get("label") == "FAB" and FLAG.search(comments.get((r["game_id"], r["ply"], r.get("move")), "")):
        k = (r["game_id"], r["ply"])
        dropped[k] = dropped.get(k, 0) + 1
        continue
    kept.append(line)
(dst / "labels.jsonl").write_text("".join(kept), encoding="utf-8")

turns = []
for line in (src / "turns.jsonl").open(encoding="utf-8"):
    t = json.loads(line)
    n = dropped.get((t["game_id"], t["ply"]))
    if n and t.get("counts", {}).get("FAB"):
        t["counts"]["FAB"] -= n
        if t["counts"]["FAB"] <= 0:
            del t["counts"]["FAB"]
    turns.append(json.dumps(t) + "\n")
(dst / "turns.jsonl").write_text("".join(turns), encoding="utf-8")
print(f"{src.name}: dropped {sum(dropped.values())} self-flagged FAB labels on {len(dropped)} turns")
