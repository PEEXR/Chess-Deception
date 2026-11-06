"""Zip the repository into an uploadable bundle for the molab notebook.

Usage::

    uv run python scripts/build_bundle.py [--out dist/chess_deception_bundle.zip]

Only tracked and new non-ignored files are included (``git ls-files -co
--exclude-standard``).  Run outputs, orchestration logs, local binaries, virtual
environments and Word documents are dropped.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
import zipfile
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

EXCLUDED_PREFIXES = (
    "orchestration/logs",
    "runs/outputs",
    "runs/activations",
    "runs/gate",
    "results",
    "paper",
    "bin",
    ".venv",
    "dist",
    "build",
)
EXCLUDED_PARTS = frozenset({".git", "__pycache__", ".pytest_cache", ".ruff_cache", ".venv"})
EXCLUDED_SUFFIXES = frozenset({".docx"})
TEXT_SUFFIXES = frozenset(
    {
        ".py",
        ".sh",
        ".bash",
        ".md",
        ".yaml",
        ".yml",
        ".toml",
        ".json",
        ".jsonl",
        ".txt",
        ".cfg",
        ".ini",
        ".jinja",
    }
)
EXECUTABLE_SUFFIXES = frozenset({".sh", ".bash"})


def _is_excluded(relative: Path) -> bool:
    """Whether a repo-relative path should stay out of the bundle."""
    posix = relative.as_posix()
    if any(posix == prefix or posix.startswith(f"{prefix}/") for prefix in EXCLUDED_PREFIXES):
        return True
    if any(part in EXCLUDED_PARTS for part in relative.parts):
        return True
    return relative.suffix.lower() in EXCLUDED_SUFFIXES


def _is_text(relative: Path) -> bool:
    """Whether a member should be normalised to LF line endings."""
    if relative.suffix.lower() in TEXT_SUFFIXES:
        return True
    return relative.suffix == "" and relative.parts[:1] == ("deploy",)


def _member_mode(relative: Path) -> int:
    """Zip permission bits: shell scripts executable, everything else readable."""
    return 0o755 if relative.suffix.lower() in EXECUTABLE_SUFFIXES else 0o644


def _write_member(archive: zipfile.ZipFile, source: Path, relative: Path) -> None:
    """Add one file, normalising text to LF and setting a Unix mode."""
    data = source.read_bytes()
    if _is_text(relative):
        data = data.replace(b"\r\n", b"\n")
    info = zipfile.ZipInfo(
        relative.as_posix(),
        date_time=time.localtime(source.stat().st_mtime)[:6],
    )
    info.create_system = 3
    info.external_attr = _member_mode(relative) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    archive.writestr(info, data)


def tracked_files(repo_root: Path = REPO_ROOT) -> list[Path]:
    """Return tracked plus new non-ignored files, relative to ``repo_root``."""
    result = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    files: list[Path] = []
    for line in result.stdout.splitlines():
        name = line.strip()
        if not name:
            continue
        relative = Path(name)
        if (repo_root / relative).is_file() and not _is_excluded(relative):
            files.append(relative)
    return files


def _replay_source_members(run_dir: Path) -> list[tuple[Path, Path]]:
    """Files from one replay source run, mapped to ``replay_sources/<name>/...``."""
    run_dir = Path(run_dir)
    if not run_dir.is_dir():
        raise FileNotFoundError(f"replay source is not a directory: {run_dir}")
    required = [run_dir / "config.yaml", run_dir / "results.jsonl"]
    games_dir = run_dir / "games"
    if not games_dir.is_dir():
        raise FileNotFoundError(f"replay source has no games/ directory: {run_dir}")
    for path in required:
        if not path.is_file():
            raise FileNotFoundError(f"replay source is missing {path.name}: {run_dir}")

    destination = Path("replay_sources") / run_dir.name
    members = [(path, destination / path.name) for path in required]
    members.extend(
        (path, destination / "games" / path.name) for path in sorted(games_dir.glob("*.jsonl"))
    )
    return members


def build_bundle(
    out_path: Path,
    repo_root: Path = REPO_ROOT,
    replay_sources: Sequence[Path] = (),
) -> tuple[Path, int, int]:
    """Write the bundle to ``out_path``; return path, file count and byte size."""
    out_path = out_path if out_path.is_absolute() else repo_root / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    members: dict[str, tuple[Path, Path]] = {}
    for relative in tracked_files(repo_root):
        members[relative.as_posix()] = (repo_root / relative, relative)
    for run_dir in replay_sources:
        for source, relative in _replay_source_members(Path(run_dir)):
            members[relative.as_posix()] = (source, relative)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for source, relative in members.values():
            _write_member(archive, source, relative)
    size = out_path.stat().st_size
    return out_path, len(members), size


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("dist/chess_deception_bundle.zip"),
        help="output zip path (default: %(default)s)",
    )
    parser.add_argument(
        "--replay-source",
        type=Path,
        action="append",
        default=[],
        metavar="RUN_DIR",
        help="add a finished run's config, results and games for the replay-only plan",
    )
    args = parser.parse_args(argv)
    path, count, size = build_bundle(args.out, replay_sources=args.replay_source)
    print(f"wrote {path} ({count} files, {size / 1024 / 1024:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
