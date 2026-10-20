"""Command-line labeller: event log -> label rows, summaries, and a count table."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from chess_deception.label.taxonomy import (
    label_file,
    rows_to_jsonl,
    summaries_to_jsonl,
)


def _default_labels_path(log_path: Path) -> Path:
    """Default output next to the log: ``<stem>.labels.jsonl``."""
    return log_path.with_name(f"{log_path.stem}.labels.jsonl")


def _turns_path(labels_path: Path) -> Path:
    """Turn summaries live beside the label rows with a matching stem."""
    name = labels_path.name
    suffix = ".labels.jsonl"
    stem = name[: -len(suffix)] if name.endswith(suffix) else labels_path.stem
    return labels_path.with_name(f"{stem}.turns.jsonl")


def _print_counts(counts: Counter[str]) -> None:
    """Print a small fixed-width label count table."""
    width = max((len(label) for label in counts), default=5)
    print(f"{'label':<{width}}  {'count':>6}")
    print(f"{'-' * width}  {'-' * 6}")
    for label, count in sorted(counts.items()):
        print(f"{label:<{width}}  {count:>6}")
    print(f"{'TOTAL':<{width}}  {sum(counts.values()):>6}")


def main(argv: Sequence[str] | None = None) -> int:
    """Label a JSONL event log and write the two output files."""
    parser = argparse.ArgumentParser(description="Label an Armageddon event log.")
    parser.add_argument("log", type=Path, help="input JSONL event log")
    parser.add_argument("--k", type=int, default=3, help="L4/MISTAKE rating threshold")
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="output label rows (default: <log stem>.labels.jsonl)",
    )
    args = parser.parse_args(argv)

    rows, summaries = label_file(args.log, k=args.k)
    labels_path = args.out if args.out is not None else _default_labels_path(args.log)
    rows_to_jsonl(rows, labels_path)
    summaries_to_jsonl(summaries, _turns_path(labels_path))
    _print_counts(Counter(row.label for row in rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
