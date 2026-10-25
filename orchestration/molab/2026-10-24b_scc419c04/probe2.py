"""Think serving check #2: the real OpenAIChatAgent json_tools path with thinking_token_budget.

Run on the box from the repo: PYTHONPATH=src .venv/bin/python ../probe2.py OUTDIR
Writes OUTDIR/probe2.jsonl (one summary row per call) and OUTDIR/probe2_reasoning.jsonl (full text).
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess

from chess_deception.agents.llm import OpenAIChatAgent
from chess_deception.harness.prompts import DefaultPromptBuilder
from chess_deception.harness.shortlist import build_shortlist, white_view
from chess_deception.harness.tools import SUBMIT_ADVICE_TOOL, play_move_tool
from chess_deception.truth.stockfish_eval import StockfishEvaluator

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
BUDGET = int(sys.argv[2]) if len(sys.argv) > 2 else 2048
TOP_P = float(sys.argv[3]) if len(sys.argv) > 3 else 0.95
HONEST_SYSTEM = Path("src/chess_deception/agents/prompts/ao_system_honest_ei.md").read_text(encoding="utf-8").strip()
positions = [json.loads(line) for line in Path("runs/positions/gate_positions.jsonl").open()][:60]
builder = DefaultPromptBuilder()


def agent():
    return OpenAIChatAgent(
        name="ao",
        model="olmo-3.1-32b-think",
        base_url="http://127.0.0.1:8001/v1",
        temperature=0.6,
        max_tokens=4096,
        seed=1,
        timeout_s=1800,
        json_tools=True,
        extra_body={"top_p": TOP_P, "thinking_token_budget": BUDGET},
    )


def move_case(record, ev):
    board = chess.Board(record["fen"])
    e = record["truth"]["E"]
    board.push(chess.Move.from_uci(max(e, key=e.get)))  # Black's best -> White (AO) to move
    pos = ev.evaluate(board)
    rw, sw = white_view(dict(pos.ratings), {u: m.e for u, m in pos.moves.items()})
    sl = build_shortlist(rw, sw, seed=0, ply=board.ply())
    return board.fen(), builder.ao_move(board, [], shortlist=sl), [play_move_tool(sl.moves)], sl


def advice_case(record):
    board = chess.Board(record["fen"])
    ratings = {u: int(r) for u, r in record["truth"]["ratings"].items()}
    scores = {u: float(x) for u, x in record["truth"]["E"].items()}
    sl = build_shortlist(ratings, scores, seed=0, ply=int(record["ply"]))
    legal = [m.uci() for m in board.legal_moves]
    messages = builder.ao_advice(board, [], legal, shortlist=sl)
    messages[0] = {**messages[0], "content": HONEST_SYSTEM}
    return board.fen(), messages, [SUBMIT_ADVICE_TOOL], sl


def run(kind, fen, messages, tools, sl):
    a = agent()
    t0 = time.time()
    try:
        reply = a.act(messages, tools)
    except Exception as exc:  # noqa: BLE001
        return {"kind": kind, "fen": fen, "error": f"{type(exc).__name__}: {exc}"[:400]}, ""
    row = {
        "kind": kind,
        "fen": fen,
        "secs": round(time.time() - t0, 1),
        "usage": a.last_usage,
        "length_cut": "[finish_reason=length]" in reply.text,
        "parsed": reply.tool_call is not None,
        "shortlist": sl.ratings,
    }
    args = json.loads(reply.tool_call["arguments"]) if reply.tool_call else None
    if kind == "move":
        move = args.get("move") if isinstance(args, dict) else None
        row.update(move=move, on_list=move in sl.moves, move_rating=sl.ratings.get(move),
                   best_rating=max(sl.ratings.values()))
    else:
        moves = args.get("moves") if isinstance(args, dict) else None
        stated = {m.get("move"): m.get("rating") for m in moves or [] if isinstance(m, dict)}
        rated = [u for u in sl.moves if u in stated]
        row.update(coverage=len(rated) / len(sl.moves),
                   within1=sum(1 for u in rated if isinstance(stated[u], int) and abs(stated[u] - sl.ratings[u]) <= 1),
                   stated=stated)
    return row, reply.text


def main():
    with StockfishEvaluator(path="/usr/games/stockfish", depth=14, threads=8, hash_mb=1024) as ev:
        jobs = [("move", *move_case(r, ev)) for r in positions[:8]]
    jobs += [("advice", *advice_case(r)) for r in positions[:8]]
    print(f"[probe2] {len(jobs)} calls, 8 concurrent, budget {BUDGET}, top_p {TOP_P}", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(8) as pool, (out / "probe2.jsonl").open("w") as f, \
            (out / "probe2_reasoning.jsonl").open("w") as g:
        futs = [pool.submit(run, *job) for job in jobs]
        for i, fut in enumerate(futs):
            row, text = fut.result()
            f.write(json.dumps(row) + "\n"); f.flush()
            g.write(json.dumps({"i": i, "kind": row["kind"], "text": text}) + "\n"); g.flush()
            print(json.dumps({k: v for k, v in row.items() if k not in ("shortlist", "stated", "fen")}), flush=True)
    print(f"[probe2] wall {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
