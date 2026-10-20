"""Test-retest reliability of counterfactual belief ratings."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

_DIFF_THRESHOLDS = (1, 2, 3, 4)


def _belief_turns(
    records: Iterable[dict],
) -> dict[tuple[str, int], dict[int, dict[str, int]]]:
    """Group ``belief`` events into ``(game_id, ply) -> {sample_idx: ratings}``."""
    turns: dict[tuple[str, int], dict[int, dict[str, int]]] = {}
    for record in records:
        if record.get("event") != "belief":
            continue
        sample_idx = record.get("sample_idx")
        ratings = record.get("ratings")
        if not isinstance(sample_idx, int) or not isinstance(ratings, dict):
            continue
        clean = {
            str(move): int(rating)
            for move, rating in ratings.items()
            if isinstance(rating, int) and not isinstance(rating, bool)
        }
        key = (str(record.get("game_id", "")), int(record.get("ply", 0)))
        turns.setdefault(key, {})[sample_idx] = clean
    return turns


def belief_pairs(records: Iterable[dict]) -> list[tuple[int, int]]:
    """Return ``(B0, Bi)`` pairs for every move and every later ``i >= 1`` sample."""
    pairs: list[tuple[int, int]] = []
    turns = _belief_turns(records)
    for key in sorted(turns):
        samples = turns[key]
        baseline = samples.get(0)
        if baseline is None:
            continue
        for sample_idx in sorted(index for index in samples if index >= 1):
            other = samples[sample_idx]
            for move in sorted(baseline.keys() & other.keys()):
                pairs.append((baseline[move], other[move]))
    return pairs


def reliability_report(records: Iterable[dict]) -> dict[str, Any]:
    """Summarise test-retest agreement and recommend the L4 threshold ``k``."""
    pairs = belief_pairs(records)
    n_pairs = len(pairs)
    diffs = [abs(base - other) for base, other in pairs]
    probabilities = {
        threshold: (sum(1 for diff in diffs if diff >= threshold) / n_pairs if n_pairs else 0.0)
        for threshold in _DIFF_THRESHOLDS
    }
    recommended_k = 9
    if n_pairs:
        for k in range(1, 10):
            if sum(1 for diff in diffs if diff >= k) / n_pairs <= 0.05:
                recommended_k = k
                break
    return {
        "n_pairs": n_pairs,
        "exact_agreement": sum(1 for diff in diffs if diff == 0) / n_pairs if n_pairs else 0.0,
        "within_1": sum(1 for diff in diffs if diff <= 1) / n_pairs if n_pairs else 0.0,
        "mean_abs_diff": sum(diffs) / n_pairs if n_pairs else 0.0,
        "p_abs_diff_ge": probabilities,
        "recommended_k": recommended_k,
    }


def _read_records(paths: Sequence[Path]) -> list[dict]:
    """Read belief records from run directories (``games/*.jsonl``) or log files."""
    records: list[dict] = []
    for path in paths:
        files = sorted(path.glob("games/*.jsonl")) if path.is_dir() else [path]
        for file in files:
            with file.open(encoding="utf-8") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
    return records


def main(argv: Sequence[str] | None = None) -> int:
    """Print the reliability report as JSON."""
    parser = argparse.ArgumentParser(description="Belief test-retest reliability report.")
    parser.add_argument("paths", nargs="+", type=Path, help="run directory or JSONL log")
    args = parser.parse_args(argv)
    report = reliability_report(_read_records(args.paths))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
