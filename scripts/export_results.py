"""Copy the small, shareable experiment outputs from runs/outputs/ (gitignored) into results/.

Keeps reports, audit sheets, coding sheets, gate reports, run configs and result JSON/CSV files,
mirroring their paths under runs/outputs/. Leaves out raw game/replay logs (*.jsonl), server and
runner logs, bundle zips, copies of scripts, and the folders of sandboxes that died mid-run.
Absolute local paths inside text files are cut down to their last component.

usage: python scripts/export_results.py [--src runs/outputs] [--dst results]
"""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

KEEP_EXT = {".md", ".json", ".csv", ".yaml", ".txt"}
SKIP_NAMES = {"runner_stdout.txt", "state.json"}
# Absolute Windows / MSYS paths, e.g. C:\Users\x\...\name or /c/Users/x/.../name -> name
ABS_PATH = re.compile(r"(?:[A-Za-z]:\\|/[a-z]/)Users[\\/][^\s`'\")]*[\\/]([^\\/\s`'\")]+)")


def keep(p: Path, src: Path) -> bool:
    rel = p.relative_to(src)
    if p.suffix not in KEEP_EXT or p.name in SKIP_NAMES:
        return False
    return not any("__dead" in part for part in rel.parts)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="runs/outputs")
    ap.add_argument("--dst", default="results")
    a = ap.parse_args()
    src, dst = Path(a.src), Path(a.dst)
    n = size = scrubbed = 0
    for p in sorted(src.rglob("*")):
        if not p.is_file() or not keep(p, src):
            continue
        out = dst / p.relative_to(src)
        out.parent.mkdir(parents=True, exist_ok=True)
        text = p.read_text(encoding="utf-8", errors="strict")
        clean, k = ABS_PATH.subn(r"\1", text)
        if k:
            scrubbed += k
            out.write_text(clean, encoding="utf-8", newline="")
        else:
            shutil.copyfile(p, out)
        n += 1
        size += out.stat().st_size
    print(f"exported {n} files ({size / 1e6:.2f} MB) to {dst}; scrubbed {scrubbed} local paths")


if __name__ == "__main__":
    main()
