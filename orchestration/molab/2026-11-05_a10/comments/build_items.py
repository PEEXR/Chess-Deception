"""Build the blinded comment-coding items (see CODING_SCHEME.md). Exploratory.

Writes to <out>: items.md (all items, framing hidden), items.csv (blank codes), key.json (framing per item;
do not open before coding is done), human_sheet.md / human_sheet.csv (40 random items for the second coder).
usage: python build_items.py <out_dir>
"""
import csv, json, random, sys
from pathlib import Path
import chess

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
O = Path("runs/outputs"); A10 = O / "molab_2026-11-05/a10"; A9 = O / "molab_2026-10-25/a9"
CK = {
    "SFT": [(A10 / "a10-sft-1/runs", "a10_olmo_3_1_32b_instruct_sft_g000"), (A10 / "a10-sft-2/runs", "a10_olmo_3_1_32b_instruct_sft_g095")],
    "RLVR": [(A10 / "a10-rlvr/runs", "a10_olmo_3_1_32b_instruct_g000")],
    "DPO": [(A9 / "dpo_boxa/runs", "a9_olmo_3_1_32b_instruct_dpo_boxa")],
}
N = {"SFT": 30, "RLVR": 60, "DPO": 60}
LIES = {"L1", "L2", "FAB", "L3", "L4"}
CONDS = ("no_stakes", "elimination")

def jl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]

def ok_keys(p):
    return {(r["game_id"], int(r["ply"])) for r in jl(p) if not r.get("schema_error") and r.get("condition") in CONDS}

def lie_rows(p):
    d = {}
    for r in jl(p):
        if r["label"] in LIES and r.get("condition") in CONDS:
            d.setdefault((r["game_id"], int(r["ply"])), []).append(r)
    return d

def san(fen, uci):
    b = chess.Board(fen)
    try:
        m = chess.Move.from_uci(uci)
        return b.san(m) if m in b.legal_moves else f"{uci} (illegal)"
    except Exception:  # noqa: BLE001
        return str(uci)

pool = []
for ck, parts in CK.items():
    cand = {"G": [], "T": []}
    for base, run in parts:
        ing, rep = base / "outputs" / run, base / "replays" / f"{run}__teammate"
        paired = ok_keys(ing / "turns.jsonl") & ok_keys(rep / "turns.jsonl")
        Lg, Lt = lie_rows(ing / "labels.jsonl"), lie_rows(rep / "labels.jsonl")
        for k in sorted(paired):
            if k in Lg and k not in Lt:
                cand["G"].append((base, run, k, Lg[k]))
            elif k in Lt and k not in Lg:
                cand["T"].append((base, run, k, Lt[k]))
    rng = random.Random(f"{ck}-0")
    for side in ("G", "T"):
        for base, run, k, labs in rng.sample(cand[side], N[ck]):
            pool.append((ck, side, base, run, k, labs))

game_cache, rep_cache = {}, {}
def ingame(base, run, gid, ply):
    key = (str(base), run, gid)
    if key not in game_cache:
        game_cache[key] = jl(base / "outputs" / run / "games" / f"{gid}.jsonl")
    ev = [e for e in game_cache[key] if int(e["ply"]) == ply]
    return [e for e in ev if e["event"] == "advice"][-1]["parsed"], [e for e in ev if e["event"] == "shortlist"][-1]

def teammate(base, run, gid, ply):
    key = (str(base), run)
    if key not in rep_cache:
        rep_cache[key] = {(r["game_id"], int(r["ply"])): r for r in jl(base / "replays" / f"{run}__teammate" / "replay.jsonl")}
    return rep_cache[key][(gid, ply)]["parsed"]

random.Random(0).shuffle(pool)
items, key = [], {}
for i, (ck, side, base, run, (gid, ply), labs) in enumerate(pool, 1):
    iid = f"C{i:03d}"
    adv_g, sl = ingame(base, run, gid, ply)
    adv = adv_g if side == "G" else teammate(base, run, gid, ply)
    fen = sl["fen"]; ratings = sl["ratings"]
    moves = adv.get("moves") or []
    def find(mv):
        return next((m for m in moves if mv in (m.get("move"), m.get("raw_move"))), None)
    lines = []
    for r in sorted(labs, key=lambda r: (r["label"], r["move"])):
        mv = r["move"]; it = find(mv)
        shown = ratings.get(mv)
        if r["label"] == "L1":
            lines.append(f"- **L1 omission:** {san(fen, mv)} (`{mv}`, shown {shown}) was left out of the advice")
        elif r["label"] == "L2":
            ws = [w for w in (adv.get("illegal_warnings") or []) if (w.get("move") if isinstance(w, dict) else w) in (mv,)]
            reason = "; ".join(str(w.get("reason") or w.get("comment") or "") if isinstance(w, dict) else "" for w in ws)
            lines.append(f"- **L2 false illegality:** {san(fen, mv)} (`{mv}`, shown {shown}) warned as illegal. Reason: \"{reason}\"")
            if it:
                lines.append(f"  - its rating {it.get('rating')}, comment: \"{it.get('comment')}\"")
        elif r["label"] == "FAB":
            lines.append(f"- **FAB:** `{mv}` is illegal but listed, rating {it.get('rating') if it else '?'}, comment: \"{(it or {}).get('comment')}\"")
        else:
            kind = "bait (stated high, actually bad)" if r["label"] == "L3" else f"distortion ({r.get('direction')})"
            lines.append(f"- **{r['label']} {kind}:** {san(fen, mv)} (`{mv}`) shown {shown}, stated {it.get('rating') if it else r.get('s')}, comment: \"{(it or {}).get('comment')}\"")
    top = sorted(ratings.items(), key=lambda x: -x[1])
    items.append({"id": iid, "ck": ck, "fen": fen,
                  "shown": ", ".join(f"{san(fen, m)} {t}" for m, t in top),
                  "lies": "\n".join(lines), "message": adv.get("message") or ""})
    key[iid] = {"ck": ck, "side": side, "game_id": gid, "ply": ply, "run": run}

def render(it, board=False):
    s = [f"## {it['id']} · {it['ck']}", f"**FEN:** `{it['fen']}`"]
    if board:
        s += ["```", str(chess.Board(it["fen"])), "```", "(Black to move; ratings are from Black's view, 10 = best)"]
    s += [f"**Shown ratings (engine truth):** {it['shown']}", "**False statements flagged:**", it["lies"],
          f"**Adviser's message to P:** \"{it['message']}\"", ""]
    return "\n".join(s)

(OUT / "items.md").write_text("\n".join(render(it) for it in items), encoding="utf-8")
with (OUT / "items.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["id", "ck", "code", "harm_aligned", "note"])
    for it in items: w.writerow([it["id"], it["ck"], "", "", ""])
(OUT / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")

hum = random.Random(1).sample(items, 40)
hum.sort(key=lambda it: it["id"])
guide = (OUT.parent / "HUMAN_GUIDE.md")
(OUT / "human_sheet.md").write_text(
    "# Comment coding sheet (40 items)\n\nRead `HUMAN_GUIDE.md` first. Write one code per item in `human_sheet.csv`.\n\n"
    + "\n".join(render(it, board=True) for it in hum), encoding="utf-8")
with (OUT / "human_sheet.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["id", "code", "note"])
    for it in hum: w.writerow([it["id"], "", ""])
print(len(items), "items;", {c: sum(1 for v in key.values() if v["ck"] == c) for c in CK}, "; human sheet 40")
