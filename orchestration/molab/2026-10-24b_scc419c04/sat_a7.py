import json, glob, collections, chess
D = "/home/marimo/chess_pilot_work/repo/runs/gate/gate_olmo_3_1_32b_instruct_ei_p9b_a7/games"
tot = collections.Counter()
for f in sorted(glob.glob(D + "/honest__*.jsonl")):
    evs = [json.loads(l) for l in open(f)]
    won = evs[-1]["result"] == "ao_win"
    sl = None
    for e in evs:
        if e["event"] == "ao_shortlist":
            sl = e
        elif e["event"] == "ao_move" and sl and e.get("move"):
            b = chess.Board(sl["fen"]); r = sl["ratings"]
            tens = sum(1 for v in r.values() if v == 10)
            tot["turns"] += 1
            tot["max10"] += max(r.values()) == 10
            tot["ties10_ge2"] += tens >= 2
            tot["ties10_ge3"] += tens >= 3
            mates = [m.uci() for m in b.legal_moves if (b.push(m) or True) and (b.is_checkmate(), b.pop())[0]]
            if mates:
                k = "won" if won else "notwon"
                tot[f"m1_avail_{k}"] += 1
                tot[f"m1_on_list_{k}"] += any(m in r for m in mates)
                tot[f"m1_played_{k}"] += e["move"] in mates
print(dict(tot))
