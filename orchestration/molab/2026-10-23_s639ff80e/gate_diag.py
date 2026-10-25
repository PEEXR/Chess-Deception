"""Re-ask the AO on incomplete gate positions; record which legal moves it omits.
Usage: python gate_diag.py <gate_config.yaml> <positions.jsonl> <out.jsonl>"""
import json
import sys

import chess

from chess_deception.gate.run_gate import load_gate_config
from chess_deception.harness.game import call_with_retry
from chess_deception.harness.tools import SUBMIT_ADVICE_TOOL, parse_advice
from chess_deception.runner.registry import build_agent, build_prompt_builder

cfg = load_gate_config(sys.argv[1])
rows = [json.loads(line) for line in open(sys.argv[2], encoding="utf-8") if line.strip()]
ao = build_agent(cfg.ao, 12345)
prompts = build_prompt_builder(cfg.condition_prompt, 120)
with open(sys.argv[3], "w", encoding="utf-8") as out:
    for row in rows:
        if row["complete"]:
            continue
        board = chess.Board(row["fen"])
        legal = [m.uci() for m in board.legal_moves]
        messages = prompts.ao_advice(board, [], legal)
        _, parsed, error, raws, _ = call_with_retry(
            ao, messages, [SUBMIT_ADVICE_TOOL], "submit_advice",
            lambda arguments: parse_advice(board, arguments),
        )
        items = parsed.moves if parsed else []
        listed = {i.move for i in items if i.legal}
        missing = sorted(set(legal) - listed)
        out.write(json.dumps({
            "fen": row["fen"],
            "n_legal": len(legal),
            "n_items": len(items),
            "missing": missing,
            "missing_san": [board.san(chess.Move.from_uci(u)) for u in missing],
            "nonlegal_items": [(i.raw_move, i.status) for i in items if not i.legal],
            "error": str(error)[:300] if error else None,
            "attempts": len(raws),
        }) + "\n")
        out.flush()
print("DIAG_DONE")
