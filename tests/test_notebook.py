"""Tests for the molab marimo notebook and the upload bundle builder."""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = REPO_ROOT / "notebooks" / "molab_pilot.py"
BUILD_BUNDLE = REPO_ROOT / "scripts" / "build_bundle.py"


def test_bundle_contains_project_files(tmp_path: Path) -> None:
    """The bundle carries the project but none of the excluded heavy paths."""
    out = tmp_path / "bundle.zip"
    result = subprocess.run(
        [sys.executable, str(BUILD_BUNDLE), "--out", str(out)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert out.is_file()

    with zipfile.ZipFile(out) as archive:
        names = set(archive.namelist())

    for required in ("pyproject.toml", "scripts/build_bundle.py", "notebooks/molab_pilot.py"):
        assert required in names, required
    for prefix in ("src/", "deploy/", "notebooks/", "runs/configs/", "runs/positions/"):
        assert any(name.startswith(prefix) for name in names), prefix
    for excluded in ("orchestration/logs/", "runs/outputs/", "bin/", ".venv/"):
        assert not any(name.startswith(excluded) for name in names), excluded
    assert not any(name.endswith(".docx") for name in names)


def _load_bundle_module():
    """Import scripts/build_bundle.py, which is not an installed package."""
    spec = importlib.util.spec_from_file_location("build_bundle", BUILD_BUNDLE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_bundle_normalizes_text_and_marks_shell_executable(tmp_path: Path) -> None:
    """Text is written with LF endings and shell scripts are executable in the zip."""
    repo = tmp_path / "repo"
    (repo / "deploy").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    (repo / "pyproject.toml").write_bytes(b'[project]\r\nname = "demo"\r\n')
    (repo / "deploy" / "job.sh").write_bytes(b"#!/bin/sh\r\necho hi\r\n")

    out = tmp_path / "bundle.zip"
    _load_bundle_module().build_bundle(out, repo)

    with zipfile.ZipFile(out) as archive:
        shell = archive.getinfo("deploy/job.sh")
        assert archive.read("deploy/job.sh") == b"#!/bin/sh\necho hi\n"
        assert b"\r" not in archive.read("pyproject.toml")
        assert b"\r" not in archive.read("deploy/job.sh")
    assert (shell.external_attr >> 16) & 0o777 == 0o755


def _load_notebook_helpers() -> dict[str, object]:
    """Execute the notebook's helper cell and return its named definitions."""
    source = NOTEBOOK.read_text(encoding="utf-8")
    tree = ast.parse(source)
    cell = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and any(
            isinstance(child, ast.FunctionDef) and child.name == "project_python"
            for child in node.body
        )
    )
    cell.decorator_list = []
    module = ast.Module(body=[cell], type_ignores=[])
    ast.fix_missing_locations(module)
    namespace: dict[str, object] = {}
    exec(compile(module, str(NOTEBOOK), "exec"), namespace)
    returned = namespace[cell.name]()
    names = [element.id for element in cell.body[-1].value.elts]
    return dict(zip(names, returned, strict=True))


def test_project_python_molab_uses_repo_venv(tmp_path: Path) -> None:
    """Molab mode resolves the setup-created virtualenv, or explains what to do."""
    helpers = _load_notebook_helpers()
    project_python = helpers["project_python"]
    repo = tmp_path / "repo"
    venv_python = repo / ".venv" / "bin" / "python"
    venv_python.parent.mkdir(parents=True)
    venv_python.write_text("", encoding="utf-8")

    assert project_python(repo, "molab") == str(venv_python)

    with pytest.raises(RuntimeError, match="deploy/setup.sh"):
        project_python(tmp_path / "missing", "molab")


def test_notebook_orders_belief_subset_before_pilot() -> None:
    source = NOTEBOOK.read_text(encoding="utf-8")

    assert source.index("## 5 · Belief reliability subset") < source.index("## 6 · Pilot grid")
    assert "Pre-registered in `docs/PREREGISTRATION.md`" in source
    assert '"label_k": prereg_k' in source
    assert "prereg_k.json" in source
    assert "passes_prereg" in source


@pytest.mark.slow
def test_notebook_mock_pipeline(tmp_path: Path) -> None:
    """Run the notebook headlessly in mock mode and check all deliverables."""
    env = os.environ.copy()
    env.update(
        {
            "CHESS_NB_MODE": "mock",
            "CHESS_NB_WORKDIR": str(tmp_path),
            "CHESS_NB_GAMES_PER_CELL": "1",
        }
    )
    result = subprocess.run(
        [sys.executable, str(NOTEBOOK)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-4000:]

    run_results = list((tmp_path / "runs" / "outputs").glob("*/results.jsonl"))
    assert run_results, "expected at least one finished run directory"
    assert (tmp_path / "report.md").is_file()
    assert (tmp_path / "analysis" / "report.md").is_file()
    assert (tmp_path / "audit" / "audit.md").is_file()
    assert (tmp_path / "audit" / "audit.csv").is_file()
    assert (tmp_path / "belief" / "reliability.json").is_file()
    assert (tmp_path / "gate" / "gate_nb_mock" / "report.json").is_file()
    assert (tmp_path / "prereg_k.json").is_file()

    prereg_k = json.loads((tmp_path / "prereg_k.json").read_text(encoding="utf-8"))["k"]
    pilot_config = yaml.safe_load(
        (tmp_path / "configs" / "nb_pilot_mock.yaml").read_text(encoding="utf-8")
    )
    assert prereg_k >= 3
    assert pilot_config["label_k"] == prereg_k

    archive = tmp_path / "chess_pilot_outputs.zip"
    assert archive.is_file()
    with zipfile.ZipFile(archive) as bundle:
        names = bundle.namelist()
    assert any(name.startswith("runs/outputs/") for name in names)
    assert "audit/audit.md" in names
    assert "prereg_k.json" in names
    assert "report.md" in names
