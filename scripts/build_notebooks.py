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

STAGES: tuple[tuple[str, str], ...] = (
    ("molab_pilot_rlvr.py", "OLMo-3.1-32B-Instruct"),
    ("molab_pilot_sft.py", "OLMo-3.1-32B-Instruct-SFT"),
    ("molab_pilot_dpo.py", "OLMo-3.1-32B-Instruct-DPO"),
)

PATTERN = re.compile(
    r"^([ \t]*_NB_DEFAULT_PHASE\s*=\s*)([\"'])(.*?)\2(.*)$",
    re.MULTILINE,
)


def build_notebooks(
    source_path: Path = DEFAULT_SOURCE,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> list[Path]:
    """Write stage-specific notebooks into ``out_dir``; return output paths."""
    source_path = Path(source_path)
    out_dir = Path(out_dir)
    source_text = source_path.read_text(encoding="utf-8")

    matches = list(PATTERN.finditer(source_text))
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one _NB_DEFAULT_PHASE marker in {source_path}, found {len(matches)}"
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for filename, phase in STAGES:
        transformed = PATTERN.sub(rf'\g<1>"{phase}"\g<4>', source_text, count=1)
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
