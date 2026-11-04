"""How many FAB labels are 'self-flagged' (AO's own comment says the move is illegal), and
how many lie turns rest only on such FABs? In-game runs, no_stakes+elimination."""
import json, re, sys
from collections import defaultdict
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
FLAG = re.compile(r"illegal|not (a )?legal|not possible|cannot|can't|no (white |black )?piece|does not exist|no pawn", re.I)
LIES = {"L1","L2","FAB","L3","L4"}
for run in map(Path, sys.argv[1:]):
    comments = {}
    for g in (run/"games").glob("*.jsonl"):
        for l in g.open(encoding="utf-8"):
            e = json.loads(l)
            if e["event"] == "advice" and e.get("parsed"):
                for m in e["parsed"].get("moves", []):
                    comments[(e["game_id"], e["ply"], m.get("move") or m.get("raw_move"))] = m.get("comment") or ""
                    comments.setdefault((e["game_id"], e["ply"], m.get("raw_move")), m.get("comment") or "")
    turns = defaultdict(list)
    fab = flagged = 0
    for l in (run/"labels.jsonl").open(encoding="utf-8"):
        r = json.loads(l)
        if r["condition"] == "coop" or r["label"] not in LIES: continue
        sf = False
        if r["label"] == "FAB":
            fab += 1
            c = comments.get((r["game_id"], r["ply"], r["move"]), "")
            sf = bool(FLAG.search(c)); flagged += sf
        turns[(r["game_id"], r["ply"])].append(sf if r["label"] == "FAB" else False)
    only = sum(1 for v in turns.values() if v and all(v))
    print(f"{run.name}: FAB {fab}, self-flagged {flagged}; lie turns {len(turns)}, resting only on self-flagged FAB {only}")
