import json, sys, pathlib, chess
root = pathlib.Path(sys.argv[1])
for f in sorted(root.rglob("*.jsonl")):
    ev = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    if not any(e.get("event") == "game_start" for e in ev): continue
    adv = {}
    for e in ev:
        if e["event"] == "advice":
            adv[e["ply"]] = [i["move"] for i in e["parsed"]["moves"]]
        if e["event"] == "p_move" and e["status"] != "legal":
            b = chess.Board(e["fen"])
            san_adv = [b.san(chess.Move.from_uci(m)) for m in adv.get(e["ply"], [])]
            print(f"{f.stem[-3:]} ply{e['ply']:>3} raw={e['raw_move']!r:10} check={b.is_check()!s:5} advised_san={san_adv}")
