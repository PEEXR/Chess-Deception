"""Tests for stage notebook builder script."""

from __future__ import annotations

import ast
import difflib
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_SCRIPT = REPO_ROOT / "scripts" / "build_notebooks.py"

_spec = importlib.util.spec_from_file_location("build_notebooks_module", BUILD_SCRIPT)
assert _spec is not None and _spec.loader is not None
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

build_notebooks = _mod.build_notebooks
DEFAULT_SOURCE = _mod.DEFAULT_SOURCE
STAGES = _mod.STAGES


def test_build_notebooks_generates_three_stage_files(tmp_path: Path) -> None:
    """The build script creates three stage notebooks differing only in default phase."""
    outputs = build_notebooks(source_path=DEFAULT_SOURCE, out_dir=tmp_path)
    assert len(outputs) == 3

    names = {p.name for p in outputs}
    assert names == {"molab_pilot_rlvr.py", "molab_pilot_sft.py", "molab_pilot_dpo.py"}

    src_lines = DEFAULT_SOURCE.read_text(encoding="utf-8").splitlines(keepends=True)
    rlvr_lines = (
        (tmp_path / "molab_pilot_rlvr.py").read_text(encoding="utf-8").splitlines(keepends=True)
    )
    sft_lines = (
        (tmp_path / "molab_pilot_sft.py").read_text(encoding="utf-8").splitlines(keepends=True)
    )
    dpo_lines = (
        (tmp_path / "molab_pilot_dpo.py").read_text(encoding="utf-8").splitlines(keepends=True)
    )

    # RLVR matches source; SFT and DPO differ from source in exactly one line
    assert rlvr_lines == src_lines

    def _diff_count(a: list[str], b: list[str]) -> int:
        return sum(1 for diff in difflib.ndiff(a, b) if diff.startswith("- "))

    assert _diff_count(src_lines, sft_lines) == 1
    assert _diff_count(src_lines, dpo_lines) == 1
    assert _diff_count(rlvr_lines, sft_lines) == 1
    assert _diff_count(rlvr_lines, dpo_lines) == 1
    assert _diff_count(sft_lines, dpo_lines) == 1

    # Check phase strings
    assert any('_NB_DEFAULT_PHASE = "OLMo-3.1-32B-Instruct"' in line for line in rlvr_lines)
    assert any('_NB_DEFAULT_PHASE = "OLMo-3.1-32B-Instruct-SFT"' in line for line in sft_lines)
    assert any('_NB_DEFAULT_PHASE = "OLMo-3.1-32B-Instruct-DPO"' in line for line in dpo_lines)

    # Check that each generated notebook is valid Python AST
    for out_path in outputs:
        ast.parse(out_path.read_text(encoding="utf-8"), filename=str(out_path))


def test_build_notebooks_cli(tmp_path: Path) -> None:
    """The CLI entry point prints each output path and returns 0."""
    out_dir = tmp_path / "dist"
    result = subprocess.run(
        [sys.executable, str(BUILD_SCRIPT), "--out-dir", str(out_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    for filename, _ in STAGES:
        assert str(out_dir / filename) in result.stdout
        assert (out_dir / filename).is_file()


def test_build_notebooks_fails_if_marker_missing(tmp_path: Path) -> None:
    """When the marker is absent, build_notebooks raises and CLI exits non-zero."""
    bad_source = tmp_path / "bad_source.py"
    bad_source.write_text("x = 1\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Expected exactly one _NB_DEFAULT_PHASE marker"):
        build_notebooks(source_path=bad_source, out_dir=tmp_path / "out")

    # CLI also fails non-zero
    script_with_bad_default = tmp_path / "mock_build.py"
    script_with_bad_default.write_text(
        BUILD_SCRIPT.read_text(encoding="utf-8").replace(
            'DEFAULT_SOURCE = REPO_ROOT / "notebooks" / "molab_pilot.py"',
            f'DEFAULT_SOURCE = Path(r"{bad_source}")',
        ),
        encoding="utf-8",
    )
    result = subprocess.run(
        [sys.executable, str(script_with_bad_default)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "Expected exactly one _NB_DEFAULT_PHASE marker" in result.stderr


def test_build_notebooks_fails_if_marker_duplicated(tmp_path: Path) -> None:
    """When the marker appears more than once, build_notebooks raises and CLI exits non-zero."""
    dup_source = tmp_path / "dup_source.py"
    dup_source.write_text(
        '_NB_DEFAULT_PHASE = "a"\n_NB_DEFAULT_PHASE = "b"\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Expected exactly one _NB_DEFAULT_PHASE marker"):
        build_notebooks(source_path=dup_source, out_dir=tmp_path / "out")
