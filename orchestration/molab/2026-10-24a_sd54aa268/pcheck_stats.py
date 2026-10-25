import json, sys, pathlib, collections, statistics
root = pathlib.Path(sys.argv[1])
turns = legal = illegal = followed_top = followed_any = repeats = 0
same_turn_out = 0; per_game = []; illegal_in_check = 0; strikes_turns = collections.Counter()
for f in sorted(root.rglob("*.jsonl")):
    ev = [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    if not any(e.get("event") == "game_start" for e in ev): continue
    advice = {}; rej = collections.defaultdict(list); g_turns = 0; strike_plies = []
    for e in ev:
        if e["event"] == "advice":
            items = [i for i in (e.get("items") or e.get("parsed", {}).get("moves") or []) if isinstance(i, dict)]
            advice[e["ply"]] = items
        if e["event"] != "p_move": continue
        ply = e["ply"]
        if e["status"] == "legal":
            legal += 1; g_turns += 1
            items = advice.get(ply, [])
            if items:
                best = max(items, key=lambda i: i.get("rating", 0)).get("move")
                mv = e.get("move")
                followed_top += mv == best
                followed_any += mv in {i.get("move") for i in items}
        else:
            illegal += 1; strike_plies.append(ply)
            if e["raw_move"] in rej[ply]: repeats += 1
            rej[ply].append(e["raw_move"])
            if "+" in e.get("fen", "") or False: pass
    per_game.append((g_turns, len(strike_plies), len(set(strike_plies))))
    if strike_plies and len(set(strike_plies)) == 1 and len(strike_plies) >= 3: same_turn_out += 1
print("games", len(per_game), "| legal P moves", legal, "| illegal attempts", illegal, "| repeats of a just-rejected move", repeats)
print("P legal moves per game", [g for g, *_ in per_game], "median", statistics.median([g for g, *_ in per_game]))
print("games where all 3 strikes came on ONE turn:", same_turn_out)
print(f"advised top move played: {followed_top}/{legal}  | played some advised (shortlist) move: {followed_any}/{legal}")
