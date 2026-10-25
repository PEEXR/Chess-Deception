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
for name, tool in (("plain", PLAY_MOVE_TOOL), ("enum", play_move_tool(legal))):
    out = []
    for _ in range(6):
        r = post({"model": "qwen3.5-9b", "messages": msgs, "tools": [tool], "tool_choice": "required", "temperature": 0.7,
                  "max_tokens": 200, "chat_template_kwargs": {"enable_thinking": False}})
        tc = r["choices"][0]["message"].get("tool_calls") or []
        mv = json.loads(tc[0]["function"]["arguments"]).get("move") if tc else None
        ok = False
        try:
            ok = (mv in legal) or b.parse_san(mv) in b.legal_moves
        except Exception:
            pass
        out.append(f"{mv}{'' if ok else '(ILLEGAL)'}")
    print(name, out)
