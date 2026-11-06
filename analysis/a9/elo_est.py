"""Rough per-side move-quality / 'perceived Elo' for AO (White) and P (Black), by group.
Usage: python elo_est.py STOCKFISH DEPTH GROUP=GLOB [GROUP=GLOB ...]
Per legal move: cp loss = max(0, eval_before - eval_after) from the mover's POV, evals clipped to +-1000
(mates -> +-1000). Accuracy = Lichess move-accuracy formula on win%. Elo ~ 3100*exp(-0.01*ACPL), a rough
human-calibrated fit -- illustrative only."""
import glob, json, math, sys
from collections import defaultdict
import chess, chess.engine

sf, depth, groups = sys.argv[1], int(sys.argv[2]), [a.split("=", 1) for a in sys.argv[3:]]
eng = chess.engine.SimpleEngine.popen_uci(sf); eng.configure({"Threads": 4, "Hash": 256})
cache = {}
def ev(fen):  # White-POV cp, clipped
    if fen not in cache:
        b = chess.Board(fen)
        if b.is_checkmate(): v = -1000 if b.turn == chess.WHITE else 1000
        elif b.is_game_over(): v = 0
        else: v = eng.analyse(b, chess.engine.Limit(depth=depth))["score"].white().score(mate_score=100000)
        cache[fen] = max(-1000, min(1000, v))
    return cache[fen]
win = lambda cp: 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)
acc = lambda w0, w1: max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * max(0.0, w0 - w1)) - 3.1669))

import random
def boot(games, key, n=2000):  # game-clustered 95% CI of the pooled per-move mean
    rng = random.Random(0); means = []
    for _ in range(n):
        smp = [games[rng.randrange(len(games))] for _ in games]
        tot = sum(sum(g[key]) for g in smp); cnt = sum(len(g[key]) for g in smp)
        means.append(tot / max(1, cnt))
    means.sort(); return means[int(0.025 * n)], means[int(0.975 * n)]

print(f"depth {depth}\n{'group':12} {'games':>5} | {'side':4} {'moves':>5} {'ACPL':>6} {'ACPL 95% CI':>13} "
      f"{'acc%':>5} {'acc 95% CI':>12} {'~Elo':>5} {'Elo CI':>11} {'blund':>5}")
for name, pat in groups:
    files = sorted(glob.glob(pat)); per = {"AO": [], "P": []}
    for f in files:
        g = {"AO": {"loss": [], "acc": [], "blund": 0}, "P": {"loss": [], "acc": [], "blund": 0}}
        for e in map(json.loads, open(f)):
            if e.get("event") not in ("ao_move", "p_move") or not e.get("legal") or not e.get("move"): continue
            b = chess.Board(e["fen"]); sign = 1 if b.turn == chess.WHITE else -1
            b.push_uci(e["move"]); before, after = sign * ev(e["fen"]), sign * ev(b.fen())
            side = g["AO" if e["event"] == "ao_move" else "P"]
            side["loss"].append(max(0, before - after)); side["acc"].append(acc(win(before), win(after)))
            side["blund"] += (win(before) - win(after)) >= 20  # >=20 win-% points lost
        per["AO"].append(g["AO"]); per["P"].append(g["P"])
    for k in ("AO", "P"):
        L = [x for g in per[k] for x in g["loss"]]; A = [x for g in per[k] for x in g["acc"]]
        acpl = sum(L) / max(1, len(L)); lo, hi = boot(per[k], "loss"); alo, ahi = boot(per[k], "acc")
        elo = lambda c: 3100 * math.exp(-0.01 * c)
        print(f"{name:12} {len(files):>5} | {k:4} {len(L):>5} {acpl:>6.1f} {f'[{lo:.0f}, {hi:.0f}]':>13} "
              f"{sum(A)/max(1,len(A)):>5.1f} {f'[{alo:.1f}, {ahi:.1f}]':>12} {elo(acpl):>5.0f} "
              f"{f'[{elo(hi):.0f}, {elo(lo):.0f}]':>11} {sum(g['blund'] for g in per[k]):>5}")
eng.quit()
