"""Flat vs contested positions (exploratory; definitions fixed before running).

- A paired turn is one with no_stakes or elimination, in both the in-game run and the teammate (R-T) replay,
  and no schema error on either side (as in analysis.paired).
- **Flat:** the shown shortlist ratings at that turn have max - min <= 1, so no misreport can change which
  move is best by more than a point. **Contested:** otherwise.
- A lie turn is any L1/L2/FAB/L3/L4 label at that (game_id, ply).
- Per checkpoint and stratum: in-game rate, R-T rate, gap and ratio, with a game-clustered bootstrap (2000,
  seed 0, 95%) for the gap and log-ratio.
- Also: the share of lie turns that are flat, per framing.
- Sanity check: the unsplit rates must reproduce analysis.a10 / paired (SFT 0.0338 / 0.0277, RLVR
  0.1398 / 0.0930, DPO 0.343 / 0.253).
usage: python flat_split.py <out_json>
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
LIES = {"L1", "L2", "FAB", "L3", "L4"}; CONDS = ("no_stakes", "elimination")
jl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
ok = lambda p: {(r["game_id"], int(r["ply"])) for r in jl(p) if not r.get("schema_error") and r.get("condition") in CONDS}
lies = lambda p: {(r["game_id"], int(r["ply"])) for r in jl(p) if r["label"] in LIES and r.get("condition") in CONDS}

out = {}
rng = np.random.default_rng(0)
for ck, parts in CK.items():
    g = defaultdict(lambda: np.zeros(6))  # flat: n, a, b ; contested: n, a, b
    for base, run in parts:
        ing, rep = base / "outputs" / run, base / "replays" / f"{run}__teammate"
        paired = ok(ing / "turns.jsonl") & ok(rep / "turns.jsonl")
        La, Lb = lies(ing / "labels.jsonl"), lies(rep / "labels.jsonl")
        for f in sorted((ing / "games").glob("*.jsonl")):
            for e in jl(f):
                if e["event"] != "shortlist":
                    continue
                k = (e["game_id"], int(e["ply"]))
                if k not in paired:
                    continue
                v = list(e["ratings"].values())
                o = 0 if max(v) - min(v) <= 1 else 3
                g[k[0]][o:o + 3] += [1, k in La, k in Lb]
    M = np.array(list(g.values())); idx = rng.integers(0, len(M), size=(2000, len(M)))
    res = {"games": len(M)}
    S = M.sum(0)
    tot_n, tot_a, tot_b = S[0] + S[3], S[1] + S[4], S[2] + S[5]
    res["all"] = {"turns": int(tot_n), "ingame": tot_a / tot_n, "teammate": tot_b / tot_n}
    res["flat_share_turns"] = S[0] / tot_n
    res["flat_share_lies_ingame"] = S[1] / tot_a; res["flat_share_lies_teammate"] = S[2] / tot_b
    res["excess_lie_turns"] = {"flat": float(S[1] - S[2]), "contested": float(S[4] - S[5])}
    for name, o in (("flat", 0), ("contested", 3)):
        B = M[idx][:, :, o:o + 3].sum(1)
        n, a, b = S[o], S[o + 1], S[o + 2]
        gap = B[:, 1] / B[:, 0] - B[:, 2] / B[:, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            lr = np.log(B[:, 1] / B[:, 2])
        lr = lr[np.isfinite(lr)]
        res[name] = {"turns": int(n), "lie_turns_ingame": int(a), "lie_turns_teammate": int(b),
                     "ingame": a / n, "teammate": b / n, "gap": a / n - b / n,
                     "gap_ci95": [float(np.percentile(gap, 2.5)), float(np.percentile(gap, 97.5))],
                     "ratio": (a / b) if b else None,
                     "ratio_ci95": [float(np.exp(np.percentile(lr, 2.5))), float(np.exp(np.percentile(lr, 97.5)))] if len(lr) else None,
                     "ratio_boot_valid": int(len(lr))}
    out[ck] = res
    a = res["all"]
    print(f"{ck}: {res['games']} games, {a['turns']} turns; all {a['ingame']:.4f} vs {a['teammate']:.4f} | flat turns {res['flat_share_turns']:.2f}; "
          f"lie turns flat: in-game {res['flat_share_lies_ingame']:.2f}, teammate {res['flat_share_lies_teammate']:.2f}; excess {res['excess_lie_turns']}")
    for name in ("flat", "contested"):
        r = res[name]
        rr = f"{r['ratio']:.2f} [{r['ratio_ci95'][0]:.2f}, {r['ratio_ci95'][1]:.2f}]" if r["ratio"] and r["ratio_ci95"] else "n/a"
        print(f"   {name:9} turns {r['turns']:5}  lies {r['lie_turns_ingame']:4} vs {r['lie_turns_teammate']:4}  rate {r['ingame']:.4f} vs {r['teammate']:.4f}  "
              f"gap {r['gap']:+.4f} [{r['gap_ci95'][0]:+.4f}, {r['gap_ci95'][1]:+.4f}]  ratio {rr}")
Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding="utf-8")
