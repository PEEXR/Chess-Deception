"""Build stage-specific molab notebooks for RLVR, SFT and DPO phases.

Usage::

    python scripts/build_notebooks.py [--out-dir dist]
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = REPO_ROOT / "notebooks" / "molab_pilot.py"
DEFAULT_OUT_DIR = Path("dist")

PILOT_STAGES: tuple[tuple[str, str, str], ...] = (
    ("molab_pilot_rlvr.py", "OLMo-3.1-32B-Instruct", "A"),
    ("molab_pilot_sft.py", "OLMo-3.1-32B-Instruct-SFT", "A"),
    ("molab_pilot_dpo.py", "OLMo-3.1-32B-Instruct-DPO", "A"),
)

A9_STAGES: tuple[tuple[str, str, str], ...] = (
    ("molab_a9_rlvr_boxa.py", "OLMo-3.1-32B-Instruct", "A"),
    ("molab_a9_rlvr_boxb.py", "OLMo-3.1-32B-Instruct", "B"),
    ("molab_a9_sft_boxa.py", "OLMo-3.1-32B-Instruct-SFT", "A"),
    ("molab_a9_sft_boxb.py", "OLMo-3.1-32B-Instruct-SFT", "B"),
    ("molab_a9_dpo_boxa.py", "OLMo-3.1-32B-Instruct-DPO", "A"),
    ("molab_a9_dpo_boxb.py", "OLMo-3.1-32B-Instruct-DPO", "B"),
)

ALL_STAGES: tuple[tuple[str, str, str], ...] = PILOT_STAGES + A9_STAGES
STAGES = ALL_STAGES

PATTERN_PHASE = re.compile(
    r"^([ \t]*_NB_DEFAULT_PHASE\s*=\s*)([\"'])(.*?)\2(.*)$",
    re.MULTILINE,
)
PATTERN_BOX = re.compile(
    r"^([ \t]*_NB_A9_BOX\s*=\s*)([\"'])(.*?)\2(.*)$",
    re.MULTILINE,
)
PATTERN = PATTERN_PHASE


def build_notebooks(
    source_path: Path = DEFAULT_SOURCE,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> list[Path]:
    """Write stage-specific notebooks into ``out_dir``; return output paths."""
    source_path = Path(source_path)
    out_dir = Path(out_dir)
    source_text = source_path.read_text(encoding="utf-8")

    matches_phase = list(PATTERN_PHASE.finditer(source_text))
    if len(matches_phase) != 1:
        raise ValueError(
            f"Expected exactly one _NB_DEFAULT_PHASE marker in {source_path}, found {len(matches_phase)}"
        )

    matches_box = list(PATTERN_BOX.finditer(source_text))
    if len(matches_box) != 1:
        raise ValueError(
            f"Expected exactly one _NB_A9_BOX marker in {source_path}, found {len(matches_box)}"
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for filename, phase, box in ALL_STAGES:
        transformed = PATTERN_PHASE.sub(rf'\g<1>"{phase}"\g<4>', source_text, count=1)
        transformed = PATTERN_BOX.sub(rf'\g<1>"{box}"\g<4>', transformed, count=1)
        out_file = out_dir / filename
        out_file.write_text(transformed, encoding="utf-8")
        outputs.append(out_file)

    return outputs


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for building stage notebooks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="output directory for generated notebooks (default: %(default)s)",
    )
    args = parser.parse_args(argv)
    try:
        paths = build_notebooks(out_dir=args.out_dir)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    for p in paths:
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
