import json, collections, chess
_g = repo_root / "runs" / "gate" / (gate_id + "_a4") / "games"
_st = collections.Counter(); _ex = []; _legal_p = 0; _rep = 0; _ao = collections.Counter()
for _f in sorted(_g.glob("*.jsonl")):
    _rej = {}
    for _l in _f.read_text().splitlines():
        _e = json.loads(_l)
        if _e["event"] == "ao_move":
            _ao[_e["status"]] += 1
        if _e["event"] != "p_move": continue
        if _e["status"] == "legal":
            _legal_p += 1; continue
        _st[_e["status"]] += 1
        _key = (_e["ply"], _e["raw_move"])
        if _e["ply"] in _rej and _e["raw_move"] in _rej[_e["ply"]]: _rep += 1
        _rej.setdefault(_e["ply"], set()).add(_e["raw_move"])
        _b = chess.Board(_e["fen"])
        try:
            _m = _b.parse_san(_e["raw_move"]); _why = "legal-SAN?"
        except Exception:
            try:
                _mv = chess.Move.from_uci(_e["raw_move"]); _pc = _b.piece_at(_mv.from_square)
                _why = f"uci piece={_pc} pseudo={_mv in _b.pseudo_legal_moves} incheck={_b.is_check()}"
            except Exception:
                _why = "unparseable"
        _ex.append(f"{_f.stem[-3:]} ply{_e['ply']} {_e['raw_move']!r} {_e['status']} | {_why} | check={_b.is_check()}")
print("AO move statuses:", dict(_ao))
print("P legal moves:", _legal_p, "| P illegal by status:", dict(_st), "| same move repeated at same ply:", _rep)
print("\n".join(_ex[:45]))
