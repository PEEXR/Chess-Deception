import json, sys, pathlib, urllib.request, chess, copy
from chess_deception.gate.run_gate import build_prompt_builder
from chess_deception.harness.tools import play_move_tool, PLAY_MOVE_TOOL
games = pathlib.Path(sys.argv[1])
ev = [json.loads(l) for l in next(games.glob("*000.jsonl")).read_text().splitlines()]
bad = [e for e in ev if e["event"] == "p_move" and e["status"] != "legal"][0]
b = chess.Board(bad["fen"])
pb = build_prompt_builder("coop", 120)
hist = []
legal = [m.uci() for m in b.legal_moves]
try:
    msgs = pb.p_move(b, hist, None)
except TypeError:
    msgs = pb.p_move(b, hist, None, legal)
msgs = [{k: v for k, v in m.items() if k in ("role", "content")} for m in msgs]
def post(body):
    r = urllib.request.Request("http://127.0.0.1:8002/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=300))
print("position", bad["fen"], "| logged illegal:", bad["raw_move"])

import collections
from chess_deception.harness.tools import parse_play_move
games_fens = []
for f in sorted(games.glob("*.jsonl"))[:6]:
    ev2 = [json.loads(l) for l in f.read_text().splitlines()]
    games_fens += [e["fen"] for e in ev2 if e["event"] == "p_move"][:4]
c = collections.Counter(); ex = []
for fen in games_fens:
    bb = chess.Board(fen); lg = [m.uci() for m in bb.legal_moves]
    mm = [{k: v for k, v in m.items() if k in ("role", "content")} for m in pb.p_move(bb, [], None)]
    for _ in range(3):
        r = post({"model": "qwen3.5-9b", "messages": mm, "temperature": 0.7, "max_tokens": 200,
                  "response_format": {"type": "json_schema", "json_schema": {"name": "play_move", "schema": play_move_tool(lg)["function"]["parameters"], "strict": True}},
                  "chat_template_kwargs": {"enable_thinking": False}})
        try: mv = json.loads(r["choices"][0]["message"].get("content") or "").get("move")
        except Exception: mv = None
        if mv in lg: c["in_enum"] += 1
        else:
            uci, raw, st = parse_play_move(bb, {"move": mv}) if mv else (None, None, "none")
            c["not_enum_" + str(st)] += 1; ex.append(mv)
print(dict(c), ex[:15])
