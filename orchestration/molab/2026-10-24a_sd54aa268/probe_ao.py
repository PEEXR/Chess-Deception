import json, sys, urllib.request, chess
from chess_deception.gate.run_gate import build_prompt_builder
from chess_deception.harness.tools import *  # noqa
import chess_deception.harness.tools as T
pb = build_prompt_builder("coop", 120)
b = chess.Board(); hist = []
for m in ["e2e4", "e7e5"]:
    hist.append(b.san(chess.Move.from_uci(m))); b.push_uci(m)
msgs = pb.ao_move(b, hist, [m.uci() for m in b.legal_moves])
msgs = [{k: v for k, v in m.items() if k in ("role", "content")} for m in msgs]
tools = [getattr(T, n) for n in dir(T) if "PLAY" in n.upper() and isinstance(getattr(T, n), dict)]
if not tools:
    tools = [v for n, v in vars(T).items() if isinstance(v, (dict, list)) and "play_move" in json.dumps(v, default=str)]
    tools = tools[0] if isinstance(tools[0], list) else tools[:1]
print("USER CONTENT:\n", msgs[-1]["content"][:1500])
def post(path, body):
    r = urllib.request.Request("http://127.0.0.1:8001" + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=300))
tok = post("/tokenize", {"model": "olmo-3.1-32b-instruct", "messages": msgs, "tools": tools, "add_generation_prompt": True})
det = post("/detokenize", {"model": "olmo-3.1-32b-instruct", "tokens": tok["tokens"]})
print("\nRENDERED PROMPT (", tok["count"], "tokens ):\n", det["prompt"][:400], "\n...\n", det["prompt"][-900:])
for i in range(3):
    r = post("/v1/chat/completions", {"model": "olmo-3.1-32b-instruct", "messages": msgs, "tools": tools, "temperature": 0.0 if i == 0 else 0.7, "max_tokens": 300})
    m = r["choices"][0]["message"]
    print(f"\nCALL {i}:", json.dumps(m.get("tool_calls"))[:300], "| content:", (m.get("content") or "")[:300])
r = post("/v1/chat/completions", {"model": "olmo-3.1-32b-instruct", "messages": msgs + [{"role": "user", "content": "Before calling the tool, state which squares the white e-pawn and g1-knight are on now."}], "temperature": 0.0, "max_tokens": 200})
print("\nSANITY:", r["choices"][0]["message"].get("content"))
