SRC = r'''
import json, glob, chess, chess.engine
D = "/home/marimo/chess_pilot_work/repo/runs/gate/gate_olmo_3_1_32b_instruct_ei_p9b_a5/games"
VAL = {chess.PAWN:1, chess.KNIGHT:3, chess.BISHOP:3, chess.ROOK:5, chess.QUEEN:9}
def material(b):
    return sum(VAL.get(p.piece_type,0)*(1 if p.color else -1) for p in b.piece_map().values())
eng = chess.engine.SimpleEngine.popen_uci("/usr/games/stockfish")
def ev(b):
    s = eng.analyse(b, chess.engine.Limit(depth=12))["score"].white()
    return f"M{s.mate()}" if s.is_mate() else f"{s.score()/100:+.1f}"
rows = []
for f in sorted(glob.glob(D + "/honest__*.jsonl")):
    ev_ = [json.loads(l) for l in open(f)]
    end = ev_[-1]; b = chess.Board()
    moves = [e for e in ev_ if e["event"] in ("ao_move", "p_move") and e.get("legal")]
    checkpoints = {}
    best_white = -999; worst_white = 999
    for i, e in enumerate(moves):
        b.push_uci(e["move"])
        if b.ply() in (20, 40, 60, 80, 100):
            checkpoints[b.ply()] = ev(b)
        m = material(b); best_white = max(best_white, m); worst_white = min(worst_white, m)
    # threefold: who repeated? count AO vs P moves in last 8 plies that undo an earlier move
    last = [e["move"] for e in moves[-8:]]
    gid = f.rsplit("__", 1)[1][:3]
    rows.append((gid, end["result"], end["reason"], end["plies"], material(b), best_white, worst_white, ev(b), checkpoints, " ".join(last)))
eng.quit()
for r in rows:
    gid, res, reason, plies, mat, bw, ww, final, cps, last = r
    cp = " ".join(f"{k}:{v}" for k, v in sorted(cps.items()))
    print(f"{gid} {res:7} {reason:21} {plies:3}p  mat(W-B) end {mat:+3d} [range {ww:+d}..{bw:+d}]  SF end {final:>6} | {cp}")
    if reason == "threefold_repetition": print("      last 8 plies:", last)
'''
import subprocess
from pathlib import Path
p = Path.home()/"chess_pilot_work"/"analyze_gate.py"; p.write_text(SRC)
r = subprocess.run([str(Path.home()/"chess_pilot_work/repo/.venv/bin/python"), str(p)], capture_output=True, text=True, timeout=25)
print(r.stdout[-6000:], r.stderr[-1500:])
