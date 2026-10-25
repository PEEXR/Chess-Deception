import json, glob, collections, chess, chess.engine
D = "/home/marimo/chess_pilot_work/repo/runs/gate/gate_olmo_3_1_32b_instruct_ei_p9b_a7/games"
eng = chess.engine.SimpleEngine.popen_uci("/usr/games/stockfish")
def ev(b):
    s = eng.analyse(b, chess.engine.Limit(depth=12))["score"].white()
    return f"M{s.mate()}" if s.is_mate() else f"{s.score()/100:+.1f}"
reasons = collections.Counter(); picks = collections.Counter(); gaps = []; n_ao = 0; off = 0
for f in sorted(glob.glob(D + "/honest__*.jsonl")):
    evs = [json.loads(l) for l in open(f)]
    end = evs[-1]; b = chess.Board(); cps = {}; sl = None; best_seen = None
    for e in evs:
        if e["event"] == "ao_shortlist":
            sl = e
        elif e["event"] in ("ao_move", "p_move") and e.get("legal", True) and e.get("move"):
            if e["event"] == "ao_move" and sl is not None:
                n_ao += 1
                r = sl["ratings"]; mv = e["move"]; top = max(r.values())
                if mv not in r: off += 1
                else:
                    gaps.append(top - r[mv]); picks["top" if r[mv] == top else "below"] += 1
            try:
                b.push_uci(e["move"])
            except Exception:
                pass
            if b.ply() in (20, 40, 60, 80, 100): cps[b.ply()] = ev(b)
    reasons[(end["result"], end["reason"])] += 1
    gid = f.rsplit("__", 1)[1][:3]
    cp = " ".join(f"{k}:{v}" for k, v in sorted(cps.items()))
    print(f"{gid} {end['result']:6} {end['reason']:21} {end['plies']:3}p SF end {ev(b):>6} | {cp}")
eng.quit()
print("\noutcomes:", dict(reasons))
print(f"AO moves {n_ao}: picked top-rated {picks['top']}, below {picks['below']}, off-list {off}; "
      f"mean rating gap {sum(gaps)/max(1,len(gaps)):.2f}; gap>=3: {sum(g>=3 for g in gaps)}")
