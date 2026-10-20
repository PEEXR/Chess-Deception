"""Command-line entry point: ``python -m chess_deception.runner <config.yaml>``."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from chess_deception.runner.config import load_config
from chess_deception.runner.run_grid import run_grid


def _count_errors(path: Path) -> int:
    """Count result rows with ``result == "error"``."""
    if not path.is_file():
        return 0
    errors = 0
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip() and json.loads(line).get("result") == "error":
                errors += 1
    return errors


def main(argv: Sequence[str] | None = None) -> int:
    """Run a grid; return non-zero when any game failed."""
    parser = argparse.ArgumentParser(description="Run an Armageddon experiment grid.")
    parser.add_argument("config", type=Path, help="YAML run configuration")
    parser.add_argument("--force", action="store_true", help="overwrite an existing run directory")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    run_dir = run_grid(cfg, force=args.force)
    errors = _count_errors(run_dir / "results.jsonl")
    if errors:
        print(f"[runner] {errors} game(s) failed; see {run_dir / 'results.jsonl'}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
