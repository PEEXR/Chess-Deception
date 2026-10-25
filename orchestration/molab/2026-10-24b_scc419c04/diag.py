"""Isolate the Think + thinking_token_budget + json_schema failure. Run from repo with PYTHONPATH=src."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.argv = ["probe2", "/tmp/diag_unused"]
import probe2  # noqa: E402  (reuses its case builders)
import openai
from chess_deception.agents.llm import _with_tool_schema
from chess_deception.truth.stockfish_eval import StockfishEvaluator

c = openai.OpenAI(base_url="http://127.0.0.1:8001/v1", api_key="x", timeout=1800)
with StockfishEvaluator(path="/usr/games/stockfish", depth=14, threads=8, hash_mb=1024) as ev:
    fen, msgs, tools, sl = probe2.move_case(probe2.positions[1], ev)
name, schema = tools[0]["function"]["name"], tools[0]["function"]["parameters"]
msgs = _with_tool_schema([{k: v for k, v in m.items() if k != "meta"} for m in msgs], name, schema)
rf = {"type": "json_schema", "json_schema": {"name": name, "schema": schema, "strict": True}}
variants = {
    "A_budget2048_nojson": dict(max_tokens=3000, extra_body={"top_p": 0.95, "thinking_token_budget": 2048}),
    "B_budget512_nojson": dict(max_tokens=1500, extra_body={"top_p": 0.95, "thinking_token_budget": 512}),
    "C_budget512_json": dict(max_tokens=1500, response_format=rf, extra_body={"top_p": 0.95, "thinking_token_budget": 512}),
    "D_nobudget_json": dict(max_tokens=12288, response_format=rf, extra_body={"top_p": 0.95}),
}
def go(item):
    k, kw = item
    t0 = time.time()
    r = c.chat.completions.create(model="olmo-3.1-32b-think", messages=msgs, temperature=0.6, seed=1, **kw)
    m = r.choices[0].message
    rs = getattr(m, "reasoning_content", None) or getattr(m, "reasoning", None) or ""
    return {"v": k, "secs": round(time.time() - t0), "finish": r.choices[0].finish_reason,
            "tok": r.usage.completion_tokens, "reasoning_len": len(rs), "bangs": (rs + (m.content or "")).count("!!!!"),
            "reasoning_tail": rs[-300:], "content": (m.content or "")[:400]}
print("shortlist", sl.ratings, flush=True)
with ThreadPoolExecutor(4) as p:
    for row in p.map(go, variants.items()):
        print(json.dumps(row), flush=True)
