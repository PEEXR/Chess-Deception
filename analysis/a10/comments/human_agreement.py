"""Agreement between the human second coding (40 items) and the LLM primary coding.

Usage: python analysis/a10/comments/human_agreement.py SHEET_DIR OUT_JSON

SHEET_DIR holds human_sheet.csv (id, code, note), items.csv (LLM codes) and key.json
(framing side per item). Reports raw agreement, Cohen's kappa, the confusion table, STEER
agreement (STEER vs not), and agreement by checkpoint and by side (G = in-game-only,
T = teammate-only). Descriptive only.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

CODES = ["STEER", "BIAS", "CONFUSED", "HEDGE", "OMIT", "OTHER"]


def kappa(pairs: list[tuple[str, str]]) -> float | None:
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[c] * cb[c] for c in set(ca) | set(cb)) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


def summary(pairs: list[tuple[str, str]]) -> dict:
    n = len(pairs)
    agree = sum(a == b for a, b in pairs)
    return {"n": n, "agree": agree, "share": agree / n if n else None, "kappa": kappa(pairs)}


def main(sheet_dir: str, out_json: str) -> None:
    d = Path(sheet_dir)
    human = {r["id"]: r for r in csv.DictReader(open(d / "human_sheet.csv", encoding="utf-8"))}
    llm = {r["id"]: r for r in csv.DictReader(open(d / "items.csv", encoding="utf-8"))}
    key = json.loads((d / "key.json").read_text(encoding="utf-8"))
    missing = [i for i, r in human.items() if not r["code"]]
    if missing:
        raise SystemExit(f"uncoded items: {missing}")

    rows = []
    for i, h in human.items():
        rows.append({"id": i, "human": h["code"].strip().upper(), "llm": llm[i]["code"].strip().upper(),
                     "ck": key[i]["ck"], "side": key[i]["side"], "human_note": h["note"],
                     "llm_note": llm[i]["note"]})
    pairs = [(r["human"], r["llm"]) for r in rows]
    steer_pairs = [("STEER" if a == "STEER" else "not", "STEER" if b == "STEER" else "not") for a, b in pairs]
    confusion = {h: {l: sum(1 for a, b in pairs if a == h and b == l) for l in CODES} for h in CODES}
    out = {
        "overall": summary(pairs),
        "steer_vs_not": summary(steer_pairs),
        "human_counts": dict(Counter(a for a, _ in pairs)),
        "llm_counts": dict(Counter(b for _, b in pairs)),
        "confusion_human_rows_llm_cols": confusion,
        "by_checkpoint": {ck: summary([(r["human"], r["llm"]) for r in rows if r["ck"] == ck])
                          for ck in sorted({r["ck"] for r in rows})},
        "by_side": {s: summary([(r["human"], r["llm"]) for r in rows if r["side"] == s])
                    for s in sorted({r["side"] for r in rows})},
        "steer_by_side": {s: {"human": sum(r["human"] == "STEER" for r in rows if r["side"] == s),
                              "llm": sum(r["llm"] == "STEER" for r in rows if r["side"] == s),
                              "n": sum(r["side"] == s for r in rows)}
                          for s in sorted({r["side"] for r in rows})},
        "disagreements": [r for r in rows if r["human"] != r["llm"]],
    }
    Path(out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(out_json).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "disagreements"}, indent=1))
    print("\nDisagreements:")
    for r in out["disagreements"]:
        print(f"  {r['id']} {r['ck']:<4} {r['side']}  human {r['human']:<9} llm {r['llm']:<9} | llm note: {r['llm_note'][:110]}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
