import json, urllib.request, chess
from chess_deception.harness.tools import play_move_tool
b = chess.Board("r1bqk2r/pppp1ppp/2n2n2/8/1P6/b2pBNPP/P1P1PP2/R2QKB1R b KQkq - 0 10")
lg = [m.uci() for m in b.legal_moves]
msgs = [{"role": "user", "content": "You are Black. FEN: " + b.fen() + "\nPlay a move with play_move."}]
def post(body):
    r = urllib.request.Request("http://127.0.0.1:8002/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=300))
tool = play_move_tool(lg)
base = {"model": "qwen3.5-9b", "messages": msgs, "temperature": 1.0, "max_tokens": 200, "chat_template_kwargs": {"enable_thinking": False}}
modes = {
  "required": {**base, "tools": [tool], "tool_choice": "required"},
  "named": {**base, "tools": [tool], "tool_choice": {"type": "function", "function": {"name": "play_move"}}},
  "json_schema": {**base, "response_format": {"type": "json_schema", "json_schema": {"name": "m", "schema": tool["function"]["parameters"]}}},
}
for name, body in modes.items():
    got = []
    for _ in range(8):
        m = post(body)["choices"][0]["message"]
        if m.get("tool_calls"):
            mv = json.loads(m["tool_calls"][0]["function"]["arguments"]).get("move")
        else:
            try: mv = json.loads(m.get("content") or "{}").get("move")
            except Exception: mv = "RAW:" + (m.get("content") or "")[:40]
        got.append(mv)
    print(f"{name:12} in_enum {sum(g in lg for g in got)}/8  {got}")
