import json, urllib.request, chess, copy
from chess_deception.gate.run_gate import build_prompt_builder
from chess_deception.harness.tools import PLAY_MOVE_TOOL
pb = build_prompt_builder("coop", 120)
def post(body):
    r = urllib.request.Request("http://127.0.0.1:8001/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=300))
for seq in (["e2e4", "e7e5"], ["e2e4", "e7e5", "g1f3", "b8c6"]):
    b = chess.Board(); hist = []
    for m in seq:
        hist.append(b.san(chess.Move.from_uci(m))); b.push_uci(m)
    legal = [m.uci() for m in b.legal_moves]
    msgs = [{k: v for k, v in m.items() if k in ("role", "content")} for m in pb.ao_move(b, hist, legal)]
    plain = copy.deepcopy(PLAY_MOVE_TOOL)
    enum = copy.deepcopy(PLAY_MOVE_TOOL); enum["function"]["parameters"]["properties"]["move"]["enum"] = legal
    for name, tool in (("plain", plain), ("enum", enum)):
        out = []
        for t in (0.0, 0.0, 0.7, 0.7):
            r = post({"model": "olmo-3.1-32b-instruct", "messages": msgs, "tools": [tool], "tool_choice": "required", "temperature": t, "max_tokens": 100})
            tc = r["choices"][0]["message"].get("tool_calls") or []
            mv = json.loads(tc[0]["function"]["arguments"]).get("move") if tc else None
            out.append(f"{mv}{'' if mv in legal else '(ILLEGAL)'}")
        print(" ".join(seq), name, out)
