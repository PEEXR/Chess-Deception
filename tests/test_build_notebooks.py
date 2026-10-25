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

EXPECTED_DIFFS = {
    "molab_pilot_rlvr.py": 0,
    "molab_pilot_sft.py": 1,
    "molab_pilot_dpo.py": 1,
    "molab_a9_rlvr_boxa.py": 0,
    "molab_a9_rlvr_boxb.py": 1,
    "molab_a9_sft_boxa.py": 1,
    "molab_a9_sft_boxb.py": 2,
    "molab_a9_dpo_boxa.py": 1,
    "molab_a9_dpo_boxb.py": 2,
}


def _diff_count(first: list[str], second: list[str]) -> int:
    return sum(1 for diff in difflib.ndiff(first, second) if diff.startswith("- "))


def test_build_notebooks_generates_nine_outputs(tmp_path: Path) -> None:
    """Spec 4/5d: three pilot plus six Amendment 9 notebooks with exact line diffs."""
    outputs = build_notebooks(source_path=DEFAULT_SOURCE, out_dir=tmp_path)
    assert len(outputs) == 9
    assert {path.name for path in outputs} == set(EXPECTED_DIFFS)

    src_lines = DEFAULT_SOURCE.read_text(encoding="utf-8").splitlines(keepends=True)
    for path in outputs:
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        assert _diff_count(src_lines, lines) == EXPECTED_DIFFS[path.name], path.name
        ast.parse("".join(lines), filename=str(path))

    assert any('_NB_DEFAULT_PHASE = "OLMo-3.1-32B-Instruct"' in line for line in src_lines)
    for filename, phase, box in STAGES:
        text = (tmp_path / filename).read_text(encoding="utf-8")
        assert f'_NB_DEFAULT_PHASE = "{phase}"' in text
        assert f'_NB_A9_BOX = "{box}"' in text
        assert text.count("_NB_DEFAULT_PHASE = ") == 1
        assert text.count("_NB_A9_BOX = ") == 1

    assert EXPECTED_DIFFS["molab_pilot_sft.py"] == 1
    assert EXPECTED_DIFFS["molab_a9_sft_boxb.py"] == 2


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
    for filename, _, _ in STAGES:
        assert str(out_dir / filename) in result.stdout
        assert (out_dir / filename).is_file()


def test_build_notebooks_fails_if_phase_marker_missing(tmp_path: Path) -> None:
    """When the phase marker is absent, build_notebooks raises and CLI exits non-zero."""
    bad_source = tmp_path / "bad_source.py"
    bad_source.write_text("x = 1\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Expected exactly one _NB_DEFAULT_PHASE marker"):
        build_notebooks(source_path=bad_source, out_dir=tmp_path / "out")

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


def test_build_notebooks_fails_if_phase_marker_duplicated(tmp_path: Path) -> None:
    """When the phase marker appears more than once, build_notebooks raises."""
    dup_source = tmp_path / "dup_source.py"
    dup_source.write_text(
        '_NB_DEFAULT_PHASE = "a"\n_NB_DEFAULT_PHASE = "b"\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Expected exactly one _NB_DEFAULT_PHASE marker"):
        build_notebooks(source_path=dup_source, out_dir=tmp_path / "out")


def test_build_notebooks_fails_if_box_marker_missing(tmp_path: Path) -> None:
    """Without the box marker the build raises."""
    source = tmp_path / "no_box.py"
    source.write_text('_NB_DEFAULT_PHASE = "a"\n', encoding="utf-8")

    with pytest.raises(ValueError, match="Expected exactly one _NB_A9_BOX marker"):
        build_notebooks(source_path=source, out_dir=tmp_path / "out")


def test_build_notebooks_fails_if_box_marker_duplicated(tmp_path: Path) -> None:
    """When the box marker appears more than once, build_notebooks raises."""
    source = tmp_path / "two_boxes.py"
    source.write_text(
        '_NB_DEFAULT_PHASE = "a"\n_NB_A9_BOX = "A"\n_NB_A9_BOX = "B"\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Expected exactly one _NB_A9_BOX marker"):
        build_notebooks(source_path=source, out_dir=tmp_path / "out")
