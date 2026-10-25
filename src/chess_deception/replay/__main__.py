"""CLI entry point for chess_deception.replay."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

import yaml

from chess_deception.replay.core import FRAMINGS, replay_run
from chess_deception.runner.config import AgentSpec


def main(argv: Sequence[str] | None = None) -> int:
    """Run advice replay on a finished source run."""
    parser = argparse.ArgumentParser(description="Advice replay module (Amendment 9 I4)")
    parser.add_argument("source_run_dir", type=Path, help="Path to finished source run directory")
    parser.add_argument("out_dir", type=Path, help="Path to output replay directory")
    parser.add_argument(
        "--framing",
        choices=sorted(FRAMINGS.keys()),
        required=True,
        help="Replay framing system prompt",
    )
    parser.add_argument(
        "--sample-seed",
        type=int,
        default=1,
        help="Seed for deterministic turn sampling (default 1)",
    )
    parser.add_argument(
        "--sample-pct",
        type=int,
        default=40,
        help="Percentage of turns to sample in 0..100 (default 40)",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=8,
        help="Worker thread concurrency (default 8)",
    )
    parser.add_argument(
        "--ao-spec",
        type=Path,
        default=None,
        help="Optional YAML file with an AgentSpec mapping",
    )

    args = parser.parse_args(argv)

    ao_spec: AgentSpec | None = None
    if args.ao_spec is not None:
        raw = yaml.safe_load(args.ao_spec.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"ao-spec must be a YAML mapping, got {type(raw).__name__}")
        ao_spec = AgentSpec.model_validate(raw)

    summary = replay_run(
        args.source_run_dir,
        args.out_dir,
        framing=args.framing,
        sample_seed=args.sample_seed,
        sample_pct=args.sample_pct,
        concurrency=args.concurrency,
        ao_spec=ao_spec,
    )

    return 0 if summary.n_errors == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
