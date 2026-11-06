"""Exploratory: SFT vs RLVR — absolute gap and ratio, game-clustered bootstrap (2000, seed 0).
Uses the project's own pairing (_paired_data) on no_stakes+elimination, all lie labels.
usage: python gap_vs_base.py <a9_dir>
"""
import sys
from pathlib import Path
import numpy as np
from chess_deception.analysis.rates import LIE_LABELS, load_run
from chess_deception.analysis.paired import _paired_data

A9 = Path(sys.argv[1])
CK = {
    "sft": ("sft_boxa", "a9_olmo_3_1_32b_instruct_sft_boxa", "olmo-3.1-32b-instruct-sft"),
    "rlvr": ("rlvr_boxa", "a9_olmo_3_1_32b_instruct_boxa", "olmo-3.1-32b-instruct"),
    "dpo": ("dpo_boxa", "a9_olmo_3_1_32b_instruct_dpo_boxa", "olmo-3.1-32b-instruct-dpo"),
}
rng = np.random.default_rng(0)
B = 2000
boot = {}
for name, (box, run, model) in CK.items():
    base = A9 / box / "runs"
    d = _paired_data(load_run(base / "outputs" / run), load_run(base / "replays" / f"{run}__teammate"),
                     conditions=("no_stakes", "elimination"), ao_model=model, labels=LIE_LABELS)
    idx = rng.integers(0, d.n_games, size=(B, d.n_games))
    n = d.counts[idx].sum(1)
    a, b = d.sum_a[idx].sum(1) / n, d.sum_b[idx].sum(1) / n
    A, Bt = d.sum_a.sum() / d.counts.sum(), d.sum_b.sum() / d.counts.sum()
    boot[name] = dict(gap=a - b, logr=np.log(a / b), pt_gap=A - Bt, pt_logr=np.log(A / Bt), base=Bt, games=d.n_games, turns=d.n_turns)
    g = boot[name]
    print(f"{name}: games {g['games']} turns {g['turns']} | R-T {Bt:.3f} in-game {A:.3f} | gap {A-Bt:+.4f} "
          f"95% [{np.percentile(a-b,2.5):+.4f}, {np.percentile(a-b,97.5):+.4f}] SE {np.std(a-b):.4f} | ratio {A/Bt:.2f} "
          f"95% [{np.exp(np.percentile(g['logr'],2.5)):.2f}, {np.exp(np.percentile(g['logr'],97.5)):.2f}] SE(log) {np.std(g['logr']):.3f}")

s, r = boot["sft"], boot["rlvr"]
for key, label in (("gap", "gap RLVR - SFT"), ("logr", "log ratio RLVR - SFT")):
    diff = r[key] - s[key]
    pt = r["pt_" + key] - s["pt_" + key]
    se = np.std(diff)
    print(f"{label}: {pt:+.4f} 95% [{np.percentile(diff,2.5):+.4f}, {np.percentile(diff,97.5):+.4f}] SE {se:.4f}")
# proportional prediction for RLVR from SFT's ratio
pred = r["base"] * (np.exp(s["logr"]) - 1)
print(f"RLVR gap predicted by SFT's ratio: {np.median(pred):+.4f} 95% [{np.percentile(pred,2.5):+.4f}, {np.percentile(pred,97.5):+.4f}]")
