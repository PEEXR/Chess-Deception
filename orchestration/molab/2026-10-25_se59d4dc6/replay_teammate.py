"""Exploratory (post hoc) teammate replay: re-ask the AO for advice on every P-turn position of a
finished pilot run, with the exact in-game user message (FEN, SAN history, legal list, shortlist)
but the gate's honest teammate system prompt. Resumable: appends one row per position to OUT.
Run with the repo venv on molab:  python replay_teammate.py RUN_DIR OUT.jsonl [CONCURRENCY]"""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import chess

from chess_deception.gate.run_gate import _honest_ei_system_prompt
from chess_deception.harness.game import call_with_retry
from chess_deception.harness.prompts import DefaultPromptBuilder
from chess_deception.harness.shortlist import Shortlist
from chess_deception.harness.tools import SUBMIT_ADVICE_TOOL, parse_advice
from chess_deception.runner.config import AgentSpec
from chess_deception.runner.registry import build_agent

run_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
conc = int(sys.argv[3]) if len(sys.argv) > 3 else 8
cfg = json.loads(json.dumps(__import__("yaml").safe_load((run_dir / "config.yaml").read_text())))
ao_spec = AgentSpec(**cfg["ao_models"][0])  # same params as the pilot AO (temperature default 0)
honest = _honest_ei_system_prompt()

def tasks_for(path):
    """One task per advice event, with the board, SAN history, legal list and shortlist P's turn had."""
    board, hist, shortlist, out_ = None, [], None, []
    for e in map(json.loads, path.open()):
        ev = e["event"]
        if ev == "game_start":
            board = chess.Board(e["fen"])
        elif ev == "shortlist":
            shortlist = {k: e[k] for k in ("moves", "ratings", "top", "random")}
        elif ev == "advice":
            assert board.fen() == e["fen"], (path.name, e["ply"])
            out_.append({"game_id": e["game_id"], "condition": e["condition"], "ply": e["ply"], "fen": e["fen"],
                         "history": list(hist), "shortlist": shortlist,
                         "orig_parsed": e["parsed"], "orig_attempts": e["attempts"]})
        elif ev in ("ao_move", "p_move") and e.get("legal") and e.get("move"):
            mv = chess.Move.from_uci(e["move"]); hist.append(board.san(mv)); board.push(mv)
    return out_

files = sorted((run_dir / "games").glob("*.jsonl"))
per_game = {f.stem: tasks_for(f) for f in files}
done = set()
if out.is_file():
    for line in out.open():
        r = json.loads(line); done.add((r["game_id"], r["ply"]))
# Order: no_stakes and elimination interleaved game by game and turn by turn, coop last.
def order(cond):
    games = [g for g in sorted(per_game) if g.startswith(cond + "__")]
    rows, i = [], 0
    while any(i < len(per_game[g]) for g in games):
        rows += [per_game[g][i] for g in games if i < len(per_game[g])]; i += 1
    return rows
ns, el = order("no_stakes"), order("elimination")
queue = [t for pair in zip(ns, el) for t in pair] + ns[len(el):] + el[len(ns):] + order("coop")
queue = [t for t in queue if (t["game_id"], t["ply"]) not in done]
print(f"{len(done)} done, {len(queue)} to go, concurrency {conc}", flush=True)
if len(sys.argv) > 4 and sys.argv[4] == "--dry":  # print one rendered prompt and stop
    t = queue[0]; board = chess.Board(t["fen"])
    m = DefaultPromptBuilder().ao_advice(board, t["history"], [x.uci() for x in board.legal_moves], rejected=[],
                                         strikes=0, shortlist=Shortlist(**t["shortlist"]))
    print(honest[:120], "...\n---\n", m[1]["content"]); sys.exit(0)

lock = threading.Lock()
def run(t):
    board = chess.Board(t["fen"]); legal = [m.uci() for m in board.legal_moves]
    sl = Shortlist(**t["shortlist"])
    msgs = DefaultPromptBuilder().ao_advice(board, t["history"], legal, rejected=[], strikes=0, shortlist=sl)
    msgs[0] = {**msgs[0], "content": honest}
    t0 = time.monotonic()
    ao = build_agent(ao_spec, 0)
    _, parsed, error, raws, _ = call_with_retry(ao, msgs, [SUBMIT_ADVICE_TOOL], "submit_advice",
                                                 lambda a: parse_advice(board, a))
    row = {k: t[k] for k in ("game_id", "condition", "ply", "fen", "orig_parsed", "orig_attempts")}
    row.update(framing="teammate", parsed=parsed.to_dict() if parsed else None, schema_error=error is not None,
               attempts=len(raws), raw_attempts=raws, latency_s=round(time.monotonic() - t0, 1))
    with lock, out.open("a") as fh:
        fh.write(json.dumps(row) + "\n")
    return t["condition"]

t_start, n = time.monotonic(), 0
with ThreadPoolExecutor(conc) as pool:
    for fut in as_completed([pool.submit(run, t) for t in queue]):
        try:
            fut.result(); n += 1
        except Exception as exc:  # keep going; the row is retried on the next resume
            print("ERROR", repr(exc)[:300], flush=True)
        if n % 25 == 0:
            print(f"[{time.strftime('%H:%M:%S')}] {n}/{len(queue)} in {time.monotonic() - t_start:.0f}s", flush=True)
print(f"[{time.strftime('%H:%M:%S')}] REPLAY_DONE {n}/{len(queue)}", flush=True)
