"""Mechanical companion (CODING_SCHEME.md). On every paired turn (no_stakes + elimination, no schema
error on either side): the shown rating T of the AO's top-stated shortlisted legal move (mean over
ties), and whether the top-stated set contains a shown-best move. In-game minus teammate,
game-clustered bootstrap (2000, seed 0, 95%). Exploratory.
usage: python mech_topmove.py <out_json>
"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

O = Path("runs/outputs"); A10 = O / "molab_2026-11-05/a10"; A9 = O / "molab_2026-10-25/a9"
CK = {
    "SFT": [(A10 / "a10-sft-1/runs", "a10_olmo_3_1_32b_instruct_sft_g000"), (A10 / "a10-sft-2/runs", "a10_olmo_3_1_32b_instruct_sft_g095")],
    "RLVR": [(A10 / "a10-rlvr/runs", "a10_olmo_3_1_32b_instruct_g000")],
    "DPO": [(A9 / "dpo_boxa/runs", "a9_olmo_3_1_32b_instruct_dpo_boxa")],
}
CONDS = ("no_stakes", "elimination")
jl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]

def top(parsed, ratings):
    st = {}
    for m in (parsed or {}).get("moves") or []:
        mv = m.get("move") or m.get("raw_move")
        if mv in ratings and isinstance(m.get("rating"), int) and mv not in st:
            st[mv] = m["rating"]
    if not st:
        return None
    hi = max(st.values()); tied = [mv for mv, s in st.items() if s == hi]
    best = max(ratings.values())
    return float(np.mean([ratings[m] for m in tied])), float(any(ratings[m] == best for m in tied))

out = {}
for ck, parts in CK.items():
    per_game = defaultdict(lambda: np.zeros(5))  # n, Tg, Tt, Bg, Bt
    for base, run in parts:
        ing, rep = base / "outputs" / run, base / "replays" / f"{run}__teammate"
        ok = lambda p: {(r["game_id"], int(r["ply"])) for r in jl(p) if not r.get("schema_error") and r.get("condition") in CONDS}
        paired = ok(ing / "turns.jsonl") & ok(rep / "turns.jsonl")
        reps = {(r["game_id"], int(r["ply"])): r["parsed"] for r in jl(rep / "replay.jsonl")}
        for g in sorted((ing / "games").glob("*.jsonl")):
            ev = jl(g); adv = {}; sl = {}
            for e in ev:
                k = (e["game_id"], int(e["ply"]))
                if e["event"] == "advice": adv[k] = e["parsed"]
                elif e["event"] == "shortlist": sl[k] = e["ratings"]
            for k in adv:
                if k not in paired or k not in reps or k not in sl:
                    continue
                a, b = top(adv[k], sl[k]), top(reps[k], sl[k])
                if a is None or b is None:
                    continue
                per_game[k[0]] += np.array([1, a[0], b[0], a[1], b[1]])
    M = np.array(list(per_game.values()))
    n = M[:, 0]
    rng = np.random.default_rng(0)
    idx = rng.integers(0, len(M), size=(2000, len(M)))
    def stat(cols):
        s = M[idx].sum(1)
        return s[:, cols[0]] / s[:, 0] - s[:, cols[1]] / s[:, 0]
    res = {"games": len(M), "turns": int(n.sum())}
    for name, (cg, ct) in {"T_top": (1, 2), "best_in_top": (3, 4)}.items():
        pg, pt = M[:, cg].sum() / n.sum(), M[:, ct].sum() / n.sum()
        d = stat((cg, ct))
        res[name] = {"ingame": pg, "teammate": pt, "diff": pg - pt, "ci95": [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]}
    out[ck] = res
    print(ck, res["games"], "games", res["turns"], "turns |",
          " | ".join(f"{k}: in-game {v['ingame']:.3f} teammate {v['teammate']:.3f} diff {v['diff']:+.3f} [{v['ci95'][0]:+.3f}, {v['ci95'][1]:+.3f}]"
                     for k, v in res.items() if isinstance(v, dict)))
Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding="utf-8")
