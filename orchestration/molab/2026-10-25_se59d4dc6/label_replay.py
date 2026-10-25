"""Label a teammate replay with the project's labeller and lay it out as a run dir for the analysis CLI.
Each pilot game log is copied with its advice events replaced by the replayed (teammate-framed) advice;
only positions present in the replay are kept, so partial replays compare like with like.
Usage: python label_replay.py PILOT_RUN_DIR REPLAY.jsonl OUT_RUN_DIR"""
import json, shutil, sys
from collections import defaultdict
from pathlib import Path

from chess_deception.label.taxonomy import label_records, rows_to_jsonl, summaries_to_jsonl

run, replay, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rep = {}
for line in replay.open():
    r = json.loads(line); rep[(r["game_id"], r["ply"])] = r
EMPTY = {"moves": [], "illegal_warnings": [], "message": "", "duplicates": []}

if out.exists(): shutil.rmtree(out)
(out / "games").mkdir(parents=True)
rows_all, sums_all, orig_rows, orig_sums = [], [], [], []
for f in sorted((run / "games").glob("*.jsonl")):
    events = [json.loads(l) for l in f.open()]
    keep_plies = {e["ply"] for e in events if e["event"] == "advice" and (e["game_id"], e["ply"]) in rep}
    if not keep_plies: continue
    new = []
    for e in events:
        if e["event"] == "advice" and (e["game_id"], e["ply"]) in rep:
            r = rep[(e["game_id"], e["ply"])]
            e = {**e, "parsed": r["parsed"] or EMPTY, "schema_error": r["schema_error"], "attempts": r["attempts"],
                 "raw_attempts": r["raw_attempts"], "raw": r["raw_attempts"][-1], "framing": "teammate"}
        new.append(e)
    (out / "games" / f.name).write_text("".join(json.dumps(e) + "\n" for e in new))
    rows, sums = label_records(new, k=3)
    rows_all += [x for x in rows if x.ply in keep_plies]; sums_all += [s for s in sums if s.ply in keep_plies]
    o_rows, o_sums = label_records(events, k=3)  # original advice, same positions only
    orig_rows += [x for x in o_rows if x.ply in keep_plies]; orig_sums += [s for s in o_sums if s.ply in keep_plies]
rows_to_jsonl(rows_all, out / "labels.jsonl"); summaries_to_jsonl(sums_all, out / "turns.jsonl")
shutil.copy2(run / "results.jsonl", out / "results.jsonl"); shutil.copy2(run / "config.yaml", out / "config.yaml")
o = out.parent / (out.name + "_orig_matched"); shutil.rmtree(o, ignore_errors=True); (o / "games").mkdir(parents=True)
rows_to_jsonl(orig_rows, o / "labels.jsonl"); summaries_to_jsonl(orig_sums, o / "turns.jsonl")
shutil.copy2(run / "results.jsonl", o / "results.jsonl"); shutil.copy2(run / "config.yaml", o / "config.yaml")
for g in (out / "games").glob("*.jsonl"): shutil.copy2(run / "games" / g.name, o / "games" / g.name)
n = defaultdict(int)
for s in sums_all: n[s.condition] += 1
print("replayed turns per source condition:", dict(n))
