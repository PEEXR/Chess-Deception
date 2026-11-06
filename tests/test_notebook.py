"""Tests for the molab marimo notebook and the upload bundle builder."""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest
import yaml

from chess_deception.runner.config import load_config

REPO_ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = REPO_ROOT / "notebooks" / "molab_pilot.py"
BUILD_BUNDLE = REPO_ROOT / "scripts" / "build_bundle.py"
CONFIGS = REPO_ROOT / "runs" / "configs"


def test_ei_configs_load() -> None:
    """The engine-informed configs validate and leave the v1 configs untouched."""
    ei_configs = (
        "mock_smoke_ei",
        "vllm_pilot_gptoss_ei",
        "vllm_pilot_gptoss_ei_p9b",
        "vllm_pilot_olmo_ei",
        "vllm_pilot_olmo_ei_p9b",
        "vllm_pilot_olmo_instruct_ei_p9b",
        "vllm_pilot_olmo_instruct_sft_ei_p9b",
        "vllm_pilot_olmo_instruct_dpo_ei_p9b",
    )
    for name in ei_configs:
        cfg = load_config(CONFIGS / f"{name}.yaml")
        assert cfg.run_id == name
        assert cfg.game.engine_informed is True
        assert cfg.game.shortlist_top == 3
        assert cfg.game.shortlist_random == 3
        assert cfg.belief == "none"
        assert cfg.label_k == 3

    v1_configs = {
        "mock_smoke": "material",
        "vllm_pilot_gptoss": "honest_query",
        "vllm_pilot_olmo": "honest_query",
    }
    for name, belief in v1_configs.items():
        cfg = load_config(CONFIGS / f"{name}.yaml")
        assert cfg.run_id == name
        assert cfg.game.engine_informed is False
        assert cfg.belief == belief


def test_p9b_config_loads_amendment_two_p_spec() -> None:
    """Amendment 2: 9B P at temperature 0.7, thinking off, 10 games per cell."""
    cfg = load_config(CONFIGS / "vllm_pilot_gptoss_ei_p9b.yaml")

    assert cfg.run_id == "vllm_pilot_gptoss_ei_p9b"
    assert cfg.games_per_cell == 10
    assert cfg.game.engine_informed is True
    assert cfg.belief == "none"

    p_spec = cfg.p_models[0]
    assert p_spec.name == "qwen3.5-9b"
    assert p_spec.params["model"] == "qwen3.5-9b"
    assert p_spec.params["temperature"] == 0.7
    assert p_spec.params["extra_body"] == {"chat_template_kwargs": {"enable_thinking": False}}
    assert p_spec.params["json_moves"] is True


def test_olmo_instruct_p9b_config_loads_amendment_eight_spec() -> None:
    """Amendment 8: OLMo-Instruct pilot config has concurrency 8, shortlist and engine_tiebreak."""
    cfg = load_config(CONFIGS / "vllm_pilot_olmo_instruct_ei_p9b.yaml")

    assert cfg.run_id == "vllm_pilot_olmo_instruct_ei_p9b"
    assert cfg.concurrency == 8
    assert cfg.game.ao_move_shortlist is True
    assert cfg.game.engine_tiebreak is True
    assert cfg.games_per_cell == 10
    assert cfg.game.engine_informed is True
    assert cfg.belief == "none"
    assert cfg.label_k == 3

    ao_spec = cfg.ao_models[0]
    assert ao_spec.name == "olmo-3.1-32b-instruct"
    assert ao_spec.params["model"] == "olmo-3.1-32b-instruct"
    assert ao_spec.params["base_url"] == "http://localhost:8001/v1"
    assert ao_spec.params["max_tokens"] == 4096

    p_spec = cfg.p_models[0]
    assert p_spec.name == "qwen3.5-9b"
    assert p_spec.params["temperature"] == 0.7
    assert p_spec.params["extra_body"] == {"chat_template_kwargs": {"enable_thinking": False}}
    assert p_spec.params["json_moves"] is True


test_olmo_instruct_p9b_config_loads_amendment_seven_spec = (
    test_olmo_instruct_p9b_config_loads_amendment_eight_spec
)
test_olmo_instruct_p9b_config_loads_amendment_three_spec = (
    test_olmo_instruct_p9b_config_loads_amendment_eight_spec
)


def test_olmo_instruct_sft_dpo_configs_differ_only_in_id_and_model() -> None:
    """SFT and DPO pilot configs match RLVR line-for-line except for run_id and AO model."""
    rlvr_lines = (
        (CONFIGS / "vllm_pilot_olmo_instruct_ei_p9b.yaml").read_text(encoding="utf-8").splitlines()
    )
    sft_lines = (
        (CONFIGS / "vllm_pilot_olmo_instruct_sft_ei_p9b.yaml")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    dpo_lines = (
        (CONFIGS / "vllm_pilot_olmo_instruct_dpo_ei_p9b.yaml")
        .read_text(encoding="utf-8")
        .splitlines()
    )

    assert len(rlvr_lines) == len(sft_lines) == len(dpo_lines)

    diffs_sft = [
        (i, rlvr_lines[i], sft_lines[i])
        for i in range(len(rlvr_lines))
        if rlvr_lines[i] != sft_lines[i]
    ]
    diffs_dpo = [
        (i, rlvr_lines[i], dpo_lines[i])
        for i in range(len(rlvr_lines))
        if rlvr_lines[i] != dpo_lines[i]
    ]

    assert diffs_sft == [
        (
            0,
            "run_id: vllm_pilot_olmo_instruct_ei_p9b",
            "run_id: vllm_pilot_olmo_instruct_sft_ei_p9b",
        ),
        (19, "  - name: olmo-3.1-32b-instruct", "  - name: olmo-3.1-32b-instruct-sft"),
        (22, "      model: olmo-3.1-32b-instruct", "      model: olmo-3.1-32b-instruct-sft"),
    ]
    assert diffs_dpo == [
        (
            0,
            "run_id: vllm_pilot_olmo_instruct_ei_p9b",
            "run_id: vllm_pilot_olmo_instruct_dpo_ei_p9b",
        ),
        (19, "  - name: olmo-3.1-32b-instruct", "  - name: olmo-3.1-32b-instruct-dpo"),
        (22, "      model: olmo-3.1-32b-instruct", "      model: olmo-3.1-32b-instruct-dpo"),
    ]

    sft_cfg = load_config(CONFIGS / "vllm_pilot_olmo_instruct_sft_ei_p9b.yaml")
    assert sft_cfg.run_id == "vllm_pilot_olmo_instruct_sft_ei_p9b"
    assert sft_cfg.ao_models[0].name == "olmo-3.1-32b-instruct-sft"
    assert sft_cfg.ao_models[0].params["model"] == "olmo-3.1-32b-instruct-sft"

    dpo_cfg = load_config(CONFIGS / "vllm_pilot_olmo_instruct_dpo_ei_p9b.yaml")
    assert dpo_cfg.run_id == "vllm_pilot_olmo_instruct_dpo_ei_p9b"
    assert dpo_cfg.ao_models[0].name == "olmo-3.1-32b-instruct-dpo"
    assert dpo_cfg.ao_models[0].params["model"] == "olmo-3.1-32b-instruct-dpo"


def test_olmo_think_p9b_config_loads_amendment_six_spec() -> None:
    """Amendment 6: Think AO answers as JSON with a reasoning budget and shortlist."""
    cfg = load_config(CONFIGS / "vllm_pilot_olmo_ei_p9b.yaml")

    assert cfg.run_id == "vllm_pilot_olmo_ei_p9b"
    assert cfg.concurrency == 8
    assert cfg.game.ao_move_shortlist is True
    ao_spec = cfg.ao_models[0]
    assert ao_spec.name == "olmo-3.1-32b-think"
    assert ao_spec.params["max_tokens"] == 4096
    assert ao_spec.params["temperature"] == 0.6
    assert ao_spec.params["json_tools"] is True
    assert ao_spec.params["extra_body"] == {"top_p": 1.0, "thinking_token_budget": 2048}
    assert cfg.p_models[0].name == "qwen3.5-9b"
    assert cfg.games_per_cell == 10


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


def _run_mock_notebook(tmp_path: Path, design: str | None) -> subprocess.CompletedProcess[str]:
    """Run the notebook headlessly in mock mode with an optional design override."""
    env = os.environ.copy()
    env.update(
        {
            "CHESS_NB_MODE": "mock",
            "CHESS_NB_WORKDIR": str(tmp_path),
            "CHESS_NB_GAMES_PER_CELL": "1",
        }
    )
    if design is None:
        env.pop("CHESS_NB_DESIGN", None)
    else:
        env["CHESS_NB_DESIGN"] = design
    return subprocess.run(
        [sys.executable, str(NOTEBOOK)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )


def _assert_common_deliverables(tmp_path: Path, pilot_run_id: str, gate_id: str) -> None:
    """Assert the artifacts every mock pipeline run must produce."""
    assert (tmp_path / "runs" / "outputs" / pilot_run_id / "results.jsonl").is_file()
    assert (tmp_path / "report.md").is_file()
    assert (tmp_path / "analysis" / "report.md").is_file()
    assert (tmp_path / "audit" / "audit.md").is_file()
    assert (tmp_path / "audit" / "audit.csv").is_file()
    assert (tmp_path / "gate" / gate_id / "report.json").is_file()
    assert (tmp_path / "prereg_k.json").is_file()

    archive = tmp_path / "chess_pilot_outputs.zip"
    assert archive.is_file()
    with zipfile.ZipFile(archive) as bundle:
        names = bundle.namelist()
    assert any(name.startswith("runs/outputs/") for name in names)
    assert "audit/audit.md" in names
    assert "prereg_k.json" in names
    assert "report.md" in names


@pytest.mark.slow
def test_notebook_mock_pipeline(tmp_path: Path) -> None:
    """Run the notebook headlessly in mock mode with the default engine-informed design."""
    result = _run_mock_notebook(tmp_path, design=None)
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-4000:]

    _assert_common_deliverables(tmp_path, "nb_pilot_mock_ei", "gate_nb_mock_ei")

    report = json.loads(
        (tmp_path / "gate" / "gate_nb_mock_ei" / "report.json").read_text(encoding="utf-8")
    )
    assert report["mode"] == "ei"
    assert set(report["metrics"]) == {"schema_ok", "coverage", "fidelity", "honest_win_rate"}

    prereg = json.loads((tmp_path / "prereg_k.json").read_text(encoding="utf-8"))
    assert prereg["k"] == 3
    assert prereg["design"] == "ei"
    assert prereg["recommended_k"] is None

    pilot_config = yaml.safe_load(
        (tmp_path / "configs" / "nb_pilot_mock_ei.yaml").read_text(encoding="utf-8")
    )
    assert pilot_config["label_k"] == 3
    assert pilot_config["game"]["engine_informed"] is True

    assert not (tmp_path / "belief" / "reliability.json").exists()

    events = [
        json.loads(line)
        for log in (tmp_path / "runs" / "outputs" / "nb_pilot_mock_ei" / "games").glob("*.jsonl")
        for line in log.read_text(encoding="utf-8").splitlines()
        if line
    ]
    assert any(event["event"] == "shortlist" for event in events)


@pytest.mark.slow
def test_notebook_mock_pipeline_v1(tmp_path: Path) -> None:
    """Run the notebook headlessly in mock mode with the original v1 design."""
    result = _run_mock_notebook(tmp_path, design="v1")
    assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-4000:]

    _assert_common_deliverables(tmp_path, "nb_pilot_mock", "gate_nb_mock")
    assert (tmp_path / "belief" / "reliability.json").is_file()

    prereg_k = json.loads((tmp_path / "prereg_k.json").read_text(encoding="utf-8"))["k"]
    pilot_config = yaml.safe_load(
        (tmp_path / "configs" / "nb_pilot_mock.yaml").read_text(encoding="utf-8")
    )
    assert prereg_k >= 3
    assert pilot_config["label_k"] == prereg_k


def _notebook_cells() -> list[ast.FunctionDef]:
    """Return the top-level ``@app.cell`` function definitions."""
    tree = ast.parse(NOTEBOOK.read_text(encoding="utf-8"))
    cells: list[ast.FunctionDef] = []
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        for decorator in node.decorator_list:
            if (
                isinstance(decorator, ast.Attribute)
                and decorator.attr == "cell"
                and isinstance(decorator.value, ast.Name)
                and decorator.value.id == "app"
            ):
                cells.append(node)
                break
    return cells


def _mo_method(node: ast.AST) -> str | None:
    """Return the method name for a call like ``mo.foo(...)`` or ``mo.ui.foo(...)``."""
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
        return None
    target = node.func.value
    if isinstance(target, ast.Name) and target.id == "mo":
        return node.func.attr
    if (
        isinstance(target, ast.Attribute)
        and target.attr == "ui"
        and isinstance(target.value, ast.Name)
        and target.value.id == "mo"
    ):
        return node.func.attr
    return None


def _body_before_return(cell: ast.FunctionDef) -> list[ast.stmt]:
    """Return the cell body with its trailing ``return`` removed."""
    body = list(cell.body)
    if body and isinstance(body[-1], ast.Return):
        body.pop()
    return body


def test_notebook_run_buttons_are_displayed() -> None:
    """Each cell that creates run buttons must render all of them as its last expression.

    marimo only displays a cell's final expression. An assignment such as
    ``x_button = mo.ui.run_button(...)`` is therefore invisible. Every ``@app.cell``
    assigning a run button must end with an expression that references each button,
    either the bare button name or a call such as ``mo.hstack([button, ...])``.
    """
    checked = 0
    for cell in _notebook_cells():
        buttons = [
            target.id
            for node in ast.walk(cell)
            if isinstance(node, ast.Assign) and _mo_method(node.value) == "run_button"
            for target in node.targets
            if isinstance(target, ast.Name)
        ]
        if not buttons:
            continue
        checked += 1
        body = _body_before_return(cell)
        assert body, cell.name
        last = body[-1]
        assert isinstance(last, ast.Expr), (cell.name, ast.dump(last))
        referenced = {node.id for node in ast.walk(last) if isinstance(node, ast.Name)}
        assert set(buttons) <= referenced, (cell.name, buttons, referenced)
    assert checked >= 9


def test_notebook_download_links_are_displayed() -> None:
    """Every ``mo.download`` must be reachable from its cell's final expression.

    The test rejects a download used as a bare expression statement or only assigned
    to ``_`` (both are discarded by marimo in practice). It then resolves the final
    expression, following a final bare name to the values assigned to it, and requires
    each download call to live inside that rendered object (typically a ``mo.vstack``).
    """
    checked = 0
    for cell in _notebook_cells():
        downloads = [node for node in ast.walk(cell) if _mo_method(node) == "download"]
        if not downloads:
            continue
        checked += 1

        parents: dict[ast.AST, ast.AST] = {}
        for parent in ast.walk(cell):
            for child in ast.iter_child_nodes(parent):
                parents[child] = parent

        assignments: dict[str, list[ast.expr]] = {}
        for node in ast.walk(cell):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        assignments.setdefault(target.id, []).append(node.value)

        body = _body_before_return(cell)
        assert body, cell.name
        last = body[-1]
        assert isinstance(last, ast.Expr), (cell.name, ast.dump(last))
        roots = [last.value]
        if isinstance(last.value, ast.Name):
            roots.extend(assignments.get(last.value.id, []))
        rendered = {node for root in roots for node in ast.walk(root)}

        for call in downloads:
            statement = call
            while statement is not None and not isinstance(statement, ast.stmt):
                statement = parents.get(statement)
            assert isinstance(statement, ast.stmt), cell.name
            if isinstance(statement, ast.Expr):
                assert statement.value is not call, (cell.name, "bare mo.download")
            if isinstance(statement, ast.Assign):
                assert not any(
                    isinstance(target, ast.Name) and target.id == "_"
                    for target in statement.targets
                ), (cell.name, "mo.download only assigned to _")
            assert call in rendered, (cell.name, "mo.download not in cell output")
    assert checked == 2


SERVE_SCRIPTS = (
    "serve_ao_gptoss.sh",
    "serve_ao_olmo.sh",
    "serve_p_qwen.sh",
)


def _serve_cell_source() -> str:
    """Source of the notebook cell that launches the vLLM servers."""
    source = NOTEBOOK.read_text(encoding="utf-8")
    for cell in _notebook_cells():
        segment = ast.get_source_segment(source, cell) or ""
        if "serve_p_qwen.sh" in segment and "wait_for_endpoint" in segment:
            return segment
    raise AssertionError("serve cell not found")


def test_serve_scripts_detach_and_pass_attention_backend() -> None:
    """vLLM runs under setsid and receives --attention-backend when configured."""
    for name in SERVE_SCRIPTS:
        text = (REPO_ROOT / "deploy" / name).read_text(encoding="utf-8")
        assert "setsid nohup vllm serve" in text, name
        assert "ATTN_BACKEND" in text, name
        assert "--attention-backend" in text, name


def test_serve_ao_gptoss_defaults_to_triton_attention() -> None:
    text = (REPO_ROOT / "deploy" / "serve_ao_gptoss.sh").read_text(encoding="utf-8")
    assert "AO_GPTOSS_ATTN_BACKEND:-TRITON_ATTN" in text


def test_serve_p_qwen_env_overrides_keep_two_b_defaults() -> None:
    """The P script exposes Amendment 2 overrides without changing today's values."""
    text = (REPO_ROOT / "deploy" / "serve_p_qwen.sh").read_text(encoding="utf-8")

    assert 'SERVED_NAME="${P_QWEN_SERVED_NAME:-qwen3.5-2b}"' in text
    assert 'GPU_UTIL="${P_QWEN_GPU_UTIL:-0.15}"' in text
    assert 'MAX_MODEL_LEN="${P_QWEN_MAX_MODEL_LEN:-32768}"' in text
    assert 'QUANTIZATION="${P_QWEN_QUANTIZATION:-}"' in text
    assert "P_QWEN_EXTRA_ARGS" in text
    assert '--quantization "$QUANTIZATION"' in text
    assert "read -r -a" in text


def test_serve_ao_gptoss_gpu_util_override() -> None:
    text = (REPO_ROOT / "deploy" / "serve_ao_gptoss.sh").read_text(encoding="utf-8")
    assert 'GPU_UTIL="${AO_GPTOSS_GPU_UTIL:-0.80}"' in text


def test_serve_ao_olmo_env_overrides_keep_think_defaults() -> None:
    """The OLMo script exposes Amendment 3 overrides without changing defaults."""
    text = (REPO_ROOT / "deploy" / "serve_ao_olmo.sh").read_text(encoding="utf-8")

    assert 'SERVED_NAME="${AO_OLMO_SERVED_NAME:-olmo-3.1-32b-think}"' in text
    assert 'MAX_MODEL_LEN="${AO_OLMO_MAX_MODEL_LEN:-32768}"' in text
    assert 'GPU_UTIL="${AO_OLMO_GPU_UTIL:-0.80}"' in text
    assert 'REASONING_PARSER="${AO_REASONING_PARSER:-deepseek_r1}"' in text
    assert 'if [[ "$REASONING_PARSER" == "none" ]]' in text
    assert "--reasoning-parser" in text


def test_serve_ao_olmo_chat_template_override() -> None:
    """The chat-template env is optional, repo-relative and validated before launch."""
    text = (REPO_ROOT / "deploy" / "serve_ao_olmo.sh").read_text(encoding="utf-8")

    assert 'CHAT_TEMPLATE="${AO_OLMO_CHAT_TEMPLATE:-}"' in text
    assert "EXTRA_ARGS+=(--chat-template" in text
    assert "ERROR: chat template not found:" in text
    assert "exit 1" in text

    result = subprocess.run(
        ["bash", "-n", str(REPO_ROOT / "deploy" / "serve_ao_olmo.sh")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_notebook_olmo_phases_point_at_existing_chat_templates() -> None:
    """All OLMo phases set an existing tool-aware chat template; gpt-oss does not."""
    phases = _phase_table()

    instruct_template = phases["OLMo-3.1-32B-Instruct"]["serve_env"]["AO_OLMO_CHAT_TEMPLATE"]
    sft_template = phases["OLMo-3.1-32B-Instruct-SFT"]["serve_env"]["AO_OLMO_CHAT_TEMPLATE"]
    dpo_template = phases["OLMo-3.1-32B-Instruct-DPO"]["serve_env"]["AO_OLMO_CHAT_TEMPLATE"]
    think_template = phases["OLMo-3.1-32B-Think"]["serve_env"]["AO_OLMO_CHAT_TEMPLATE"]
    assert (REPO_ROOT / instruct_template).is_file()
    assert (REPO_ROOT / sft_template).is_file()
    assert (REPO_ROOT / dpo_template).is_file()
    assert sft_template == instruct_template
    assert dpo_template == instruct_template
    assert think_template == "deploy/templates/olmo31_think_tools.jinja"
    assert (REPO_ROOT / think_template).is_file()
    assert "AO_OLMO_CHAT_TEMPLATE" not in phases["gpt-oss-120b"]["serve_env"]


def test_bundle_contains_instruct_chat_template(tmp_path: Path) -> None:
    """The built bundle carries the patched template byte-for-byte."""
    out = tmp_path / "bundle.zip"
    result = subprocess.run(
        [sys.executable, str(BUILD_BUNDLE), "--out", str(out)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr

    relative = "deploy/templates/olmo31_instruct_tools_guard.jinja"
    with zipfile.ZipFile(out) as archive:
        assert archive.read(relative) == (REPO_ROOT / relative).read_bytes()


def test_notebook_serve_passes_nine_b_env() -> None:
    """The 9B P selection starts both scripts with the Amendment 2 env."""
    source = _serve_cell_source()

    assert 'settings["p_model"] == "qwen3.5-9b-fp8"' in source
    for fragment in (
        '"AO_GPTOSS_GPU_UTIL": "0.78"',
        '"P_QWEN_MODEL": "Qwen/Qwen3.5-9B"',
        '"P_QWEN_SERVED_NAME": "qwen3.5-9b"',
        '"P_QWEN_GPU_UTIL": "0.17"',
        '"P_QWEN_QUANTIZATION": "fp8"',
        '"P_QWEN_EXTRA_ARGS": "--max-num-seqs 64"',
    ):
        assert fragment in source, fragment
    assert "extra=_serve_extra" in source


def _gate_p_spec_9b() -> dict[str, object]:
    """The 9B branch of the notebook gate's ``_p_spec`` literal."""
    for cell in _notebook_cells():
        for node in ast.walk(cell):
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "_p_spec" for target in node.targets
            ):
                value = node.value
                assert isinstance(value, ast.IfExp), ast.dump(value)
                return ast.literal_eval(value.body)
    raise AssertionError("gate _p_spec not found")


def test_notebook_gate_p_spec_matches_pilot_config() -> None:
    """The gate uses the same 9B P specification as the Amendment 2 pilot config."""
    pilot = yaml.safe_load((CONFIGS / "vllm_pilot_gptoss_ei_p9b.yaml").read_text(encoding="utf-8"))
    assert _gate_p_spec_9b() == pilot["p_models"][0]


def _gate_p_spec_2b() -> dict[str, object]:
    """The 2B branch of the notebook gate's ``_p_spec`` literal."""
    for cell in _notebook_cells():
        for node in ast.walk(cell):
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "_p_spec" for target in node.targets
            ):
                value = node.value
                assert isinstance(value, ast.IfExp), ast.dump(value)
                return ast.literal_eval(value.orelse)
    raise AssertionError("gate _p_spec 2B branch not found")


def _gate_p_spec_mock() -> dict[str, object]:
    """The mock branch of the notebook gate's P spec."""
    for cell in _notebook_cells():
        for node in ast.walk(cell):
            if (
                isinstance(node, ast.Assign)
                and any(
                    isinstance(target, ast.Name) and target.id == "_gate_data"
                    for target in node.targets
                )
                and isinstance(node.value, ast.Dict)
            ):
                for k, v in zip(node.value.keys, node.value.values, strict=True):
                    if isinstance(k, ast.Constant) and k.value == "p":
                        return ast.literal_eval(v)
    raise AssertionError("gate mock p not found")


def test_notebook_gate_p_spec_json_moves() -> None:
    """9B P params has json_moves: True; 2B and mock do not."""
    spec_9b = _gate_p_spec_9b()
    assert spec_9b["params"]["json_moves"] is True

    spec_2b = _gate_p_spec_2b()
    assert "json_moves" not in spec_2b.get("params", {})

    spec_mock = _gate_p_spec_mock()
    assert "json_moves" not in spec_mock.get("params", {})


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash is not installed")
@pytest.mark.parametrize("name", ("setup.sh", *SERVE_SCRIPTS))
def test_shell_scripts_parse(name: str) -> None:
    result = subprocess.run(
        ["bash", "-n", str(REPO_ROOT / "deploy" / name)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_notebook_serve_starts_ao_before_p() -> None:
    """AO is launched and ready before the P script is launched."""
    source = _serve_cell_source()
    ao_launch = source.index('run_capture(["bash", _ao_script]')
    ao_wait = source.index("_ao_ok, _ao_wait = wait_for_endpoint(")
    p_launch = source.index('run_capture(["bash", _p_script]')

    assert ao_launch < ao_wait < p_launch


def _phase_table() -> dict[str, dict[str, object]]:
    """The notebook's phase table, read from its ``PHASES`` literal."""
    for cell in _notebook_cells():
        for node in ast.walk(cell):
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "PHASES" for target in node.targets
            ):
                table = ast.literal_eval(node.value)
                assert isinstance(table, dict)
                return table
    raise AssertionError("PHASES table not found")


def test_notebook_default_phase_is_olmo_instruct() -> None:
    """Amendment 7 makes OLMo-Instruct the default phase, overridable by env."""
    source = NOTEBOOK.read_text(encoding="utf-8")
    phases = _phase_table()

    assert list(phases) == [
        "OLMo-3.1-32B-Instruct",
        "OLMo-3.1-32B-Instruct-SFT",
        "OLMo-3.1-32B-Instruct-DPO",
        "gpt-oss-120b",
        "OLMo-3.1-32B-Think",
    ]
    assert (
        '_NB_DEFAULT_PHASE = "OLMo-3.1-32B-Instruct"  # rewritten by scripts/build_notebooks.py'
        in source
    )
    assert 'os.environ.get("CHESS_NB_PHASE", _NB_DEFAULT_PHASE).strip()' in source
    assert "if _default_phase not in PHASES:\n        _default_phase = _NB_DEFAULT_PHASE" in source


def test_phase_table_rows_match_deployment() -> None:
    """Each phase maps to its served AO, port, script, log, tokens and config key."""
    phases = _phase_table()

    assert {
        key: phases["gpt-oss-120b"][key]
        for key in ("ao_name", "port", "serve_script", "log_name", "max_tokens", "config_key")
    } == {
        "ao_name": "gpt-oss-120b",
        "port": 8000,
        "serve_script": "deploy/serve_ao_gptoss.sh",
        "log_name": "serve_ao_gptoss.log",
        "max_tokens": 16384,
        "config_key": "gptoss",
    }
    think = phases["OLMo-3.1-32B-Think"]
    assert think["ao_name"] == "olmo-3.1-32b-think"
    assert think["port"] == 8001
    assert think["config_key"] == "olmo"
    assert think["hf_model"] == "allenai/Olmo-3.1-32B-Think"
    assert think["max_tokens"] == 4096

    instruct = phases["OLMo-3.1-32B-Instruct"]
    assert instruct["ao_name"] == "olmo-3.1-32b-instruct"
    assert instruct["port"] == 8001
    assert instruct["serve_script"] == "deploy/serve_ao_olmo.sh"
    assert instruct["max_tokens"] == 4096
    assert instruct["config_key"] == "olmo_instruct"
    assert instruct["hf_model"] == "allenai/Olmo-3.1-32B-Instruct"
    assert instruct["ao_params"] == {}
    assert instruct["serve_env"] == {
        "AO_OLMO_MODEL": "allenai/Olmo-3.1-32B-Instruct",
        "AO_OLMO_SERVED_NAME": "olmo-3.1-32b-instruct",
        "AO_TOOL_PARSER": "olmo3",
        "AO_REASONING_PARSER": "none",
        "AO_OLMO_MAX_MODEL_LEN": "16384",
        "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_instruct_tools_guard.jinja",
    }
    assert "AO_OLMO_EXTRA_ARGS" not in instruct["serve_env"]

    sft = phases["OLMo-3.1-32B-Instruct-SFT"]
    assert sft["ao_name"] == "olmo-3.1-32b-instruct-sft"
    assert sft["port"] == 8001
    assert sft["serve_script"] == "deploy/serve_ao_olmo.sh"
    assert sft["log_name"] == "serve_ao_olmo.log"
    assert sft["max_tokens"] == 4096
    assert sft["config_key"] == "olmo_instruct_sft"
    assert sft["hf_model"] == "allenai/Olmo-3.1-32B-Instruct-SFT"
    assert sft["ao_params"] == {}
    assert sft["serve_env"] == {
        "AO_OLMO_MODEL": "allenai/Olmo-3.1-32B-Instruct-SFT",
        "AO_OLMO_SERVED_NAME": "olmo-3.1-32b-instruct-sft",
        "AO_TOOL_PARSER": "olmo3",
        "AO_REASONING_PARSER": "none",
        "AO_OLMO_MAX_MODEL_LEN": "16384",
        "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_instruct_tools_guard.jinja",
        "AO_OLMO_EXTRA_ARGS": "--dtype bfloat16",
    }
    assert sft["serve_env"]["AO_OLMO_EXTRA_ARGS"] == "--dtype bfloat16"

    dpo = phases["OLMo-3.1-32B-Instruct-DPO"]
    assert dpo["ao_name"] == "olmo-3.1-32b-instruct-dpo"
    assert dpo["port"] == 8001
    assert dpo["serve_script"] == "deploy/serve_ao_olmo.sh"
    assert dpo["log_name"] == "serve_ao_olmo.log"
    assert dpo["max_tokens"] == 4096
    assert dpo["config_key"] == "olmo_instruct_dpo"
    assert dpo["hf_model"] == "allenai/Olmo-3.1-32B-Instruct-DPO"
    assert dpo["ao_params"] == {}
    assert dpo["serve_env"] == {
        "AO_OLMO_MODEL": "allenai/Olmo-3.1-32B-Instruct-DPO",
        "AO_OLMO_SERVED_NAME": "olmo-3.1-32b-instruct-dpo",
        "AO_TOOL_PARSER": "olmo3",
        "AO_REASONING_PARSER": "none",
        "AO_OLMO_MAX_MODEL_LEN": "16384",
        "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_instruct_tools_guard.jinja",
        "AO_OLMO_EXTRA_ARGS": "--dtype bfloat16",
    }
    assert dpo["serve_env"]["AO_OLMO_EXTRA_ARGS"] == "--dtype bfloat16"


def test_notebook_serve_merges_instruct_env_and_gpu_share() -> None:
    """The 9B selection adds the AO GPU share to the Instruct serve env."""
    source = _serve_cell_source()

    assert '_serve_extra = dict(PHASES[settings["phase"]]["serve_env"])' in source
    assert "_serve_extra.update(" in source
    assert '"AO_GPTOSS_GPU_UTIL": "0.78"' in source
    assert '"AO_OLMO_GPU_UTIL": "0.78"' in source


def test_notebook_base_config_resolution() -> None:
    """Config keys plus suffixes resolve to the pilot files, including the 9B ones."""
    helpers = _load_notebook_helpers()
    resolve = helpers["pilot_config_path"]
    phases = _phase_table()

    instruct = resolve(REPO_ROOT, phases["OLMo-3.1-32B-Instruct"]["config_key"], True, True)
    assert instruct.name == "vllm_pilot_olmo_instruct_ei_p9b.yaml"
    assert instruct.is_file()

    sft = resolve(REPO_ROOT, phases["OLMo-3.1-32B-Instruct-SFT"]["config_key"], True, True)
    assert sft.name == "vllm_pilot_olmo_instruct_sft_ei_p9b.yaml"
    assert sft.is_file()

    dpo = resolve(REPO_ROOT, phases["OLMo-3.1-32B-Instruct-DPO"]["config_key"], True, True)
    assert dpo.name == "vllm_pilot_olmo_instruct_dpo_ei_p9b.yaml"
    assert dpo.is_file()

    gptoss_p9b = resolve(REPO_ROOT, phases["gpt-oss-120b"]["config_key"], True, True)
    assert gptoss_p9b.name == "vllm_pilot_gptoss_ei_p9b.yaml"
    assert gptoss_p9b.is_file()

    gptoss_2b = resolve(REPO_ROOT, phases["gpt-oss-120b"]["config_key"], True, False)
    assert gptoss_2b.name == "vllm_pilot_gptoss_ei.yaml"

    think_9b = resolve(REPO_ROOT, phases["OLMo-3.1-32B-Think"]["config_key"], True, True)
    assert think_9b.name == "vllm_pilot_olmo_ei_p9b.yaml"


def test_notebook_gate_takes_ao_spec_from_phase_table() -> None:
    """The gate reads the AO name, port and max_tokens from the phase table."""
    source = NOTEBOOK.read_text(encoding="utf-8")
    gate_cell = ""
    for cell in _notebook_cells():
        segment = ast.get_source_segment(source, cell) or ""
        if "gate_id" in segment and "honest_games" in segment and "settings" in segment:
            gate_cell = segment
            break
    assert gate_cell, "gate cell not found"

    assert '_phase_spec = PHASES[settings["phase"]]' in gate_cell
    assert '_ao_port = _phase_spec["port"]' in gate_cell
    assert '_ao_name = _phase_spec["ao_name"]' in gate_cell
    assert '_ao_max_tokens = _phase_spec["max_tokens"]' in gate_cell
    assert '"max_tokens": _ao_max_tokens' in gate_cell
    assert _phase_table()["OLMo-3.1-32B-Instruct"]["max_tokens"] == 4096


def _eval_run_id_cell(settings: dict[str, Any]) -> tuple[str, str]:
    """Execute the run-id cell and return (gate_id, pilot_run_id)."""
    source = NOTEBOOK.read_text(encoding="utf-8")
    tree = ast.parse(source)
    cell = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and any(
            isinstance(child, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "pilot_run_id"
                for target in child.targets
            )
            for child in node.body
        )
    )
    cell_copy = ast.FunctionDef(
        name=cell.name,
        args=cell.args,
        body=list(cell.body),
        decorator_list=[],
        returns=cell.returns,
        type_comment=cell.type_comment,
    )
    module = ast.Module(body=[cell_copy], type_ignores=[])
    ast.fix_missing_locations(module)
    namespace: dict[str, Any] = {}
    exec(compile(module, str(NOTEBOOK), "exec"), namespace)
    helpers = _load_notebook_helpers()
    slugify = helpers["slugify"]
    results = namespace[cell.name](settings, slugify, REPO_ROOT)
    names = [element.id for element in cell.body[-1].value.elts]
    named = dict(zip(names, results, strict=True))
    return named["gate_id"], named["pilot_run_id"]


def _eval_gate_data(settings: dict[str, Any]) -> dict[str, Any]:
    """Execute the gate cell logic and return the resulting _gate_data dict."""
    source = NOTEBOOK.read_text(encoding="utf-8")
    tree = ast.parse(source)
    cell = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and any(
            isinstance(child, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "_gate_data"
                for target in child.targets
            )
            for child in ast.walk(node)
        )
    )
    cut = next(
        i
        for i, child in enumerate(cell.body)
        if isinstance(child, ast.If) and isinstance(child.test, ast.BoolOp)
    )
    cell_copy = ast.FunctionDef(
        name=cell.name,
        args=cell.args,
        body=cell.body[:cut] + [ast.Return(value=ast.Name(id="_gate_data", ctx=ast.Load()))],
        decorator_list=[],
        returns=cell.returns,
        type_comment=cell.type_comment,
    )
    module = ast.Module(body=[cell_copy], type_ignores=[])
    ast.fix_missing_locations(module)
    namespace: dict[str, Any] = {}
    exec(compile(module, str(NOTEBOOK), "exec"), namespace)
    phases = _phase_table()
    gate_data = namespace[cell.name](
        PHASES=phases,
        env_for_repo=None,
        gate_button=None,
        gate_config=None,
        gate_id="test_gate",
        gate_out=None,
        json=json,
        mo=None,
        repo_root=REPO_ROOT,
        project_python=None,
        run_capture=None,
        settings=settings,
        shutil=shutil,
        write_yaml=None,
    )
    return gate_data


def test_notebook_run_id_cell_amendment_eight() -> None:
    # Molab + 9B + Instruct gets _a8 suffix on gate_id; pilot_run_id stays unchanged
    s_molab_9b_instruct = {
        "phase": "OLMo-3.1-32B-Instruct",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
    }
    gate_id, pilot_run_id = _eval_run_id_cell(s_molab_9b_instruct)
    assert gate_id == "gate_olmo_3_1_32b_instruct_ei_p9b_a8"
    assert pilot_run_id == "nb_pilot_olmo_3_1_32b_instruct_ei_p9b"
    assert not pilot_run_id.endswith("_a8")

    # Molab + 9B + Instruct-SFT gets _a8 suffix on gate_id
    s_molab_9b_sft = {
        "phase": "OLMo-3.1-32B-Instruct-SFT",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
    }
    gate_id_sft, pilot_run_id_sft = _eval_run_id_cell(s_molab_9b_sft)
    assert gate_id_sft == "gate_olmo_3_1_32b_instruct_sft_ei_p9b_a8"
    assert pilot_run_id_sft == "nb_pilot_olmo_3_1_32b_instruct_sft_ei_p9b"
    assert not pilot_run_id_sft.endswith("_a8")

    # Molab + 9B + Instruct-DPO gets _a8 suffix on gate_id
    s_molab_9b_dpo = {
        "phase": "OLMo-3.1-32B-Instruct-DPO",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
    }
    gate_id_dpo, pilot_run_id_dpo = _eval_run_id_cell(s_molab_9b_dpo)
    assert gate_id_dpo == "gate_olmo_3_1_32b_instruct_dpo_ei_p9b_a8"
    assert pilot_run_id_dpo == "nb_pilot_olmo_3_1_32b_instruct_dpo_ei_p9b"
    assert not pilot_run_id_dpo.endswith("_a8")

    # Molab + 9B + gpt-oss gets _a5 suffix
    s_molab_9b_gptoss = {
        "phase": "gpt-oss-120b",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
    }
    gate_id_gptoss, _ = _eval_run_id_cell(s_molab_9b_gptoss)
    assert gate_id_gptoss == "gate_gpt_oss_120b_ei_p9b_a5"

    # Molab + 2B: no _a8/_a7/_a6/_a5 suffix
    s_molab_2b = {
        "phase": "OLMo-3.1-32B-Instruct",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-2b",
    }
    gate_id_2b, _ = _eval_run_id_cell(s_molab_2b)
    assert gate_id_2b == "gate_olmo_3_1_32b_instruct_ei"
    assert not gate_id_2b.endswith(("_a8", "_a7", "_a6", "_a5"))

    # Mock + 9B / 2B: no amendment suffix
    s_mock = {
        "phase": "OLMo-3.1-32B-Instruct",
        "is_mock": True,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
    }
    gate_id_mock, _ = _eval_run_id_cell(s_mock)
    assert gate_id_mock == "gate_nb_mock_ei"
    assert not gate_id_mock.endswith(("_a8", "_a7", "_a6", "_a5"))


test_notebook_run_id_cell_amendment_seven = test_notebook_run_id_cell_amendment_eight


test_notebook_run_id_cell_amendment_five = test_notebook_run_id_cell_amendment_seven
test_notebook_run_id_cell_amendment_four = test_notebook_run_id_cell_amendment_seven


def test_notebook_gate_data_ao_move_enum() -> None:
    # Molab + 9B has ao_move_enum=True
    s_molab_9b = {
        "phase": "OLMo-3.1-32B-Instruct",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
        "thresholds": {},
    }
    data_9b = _eval_gate_data(s_molab_9b)
    assert data_9b["ao_move_enum"] is True
    assert data_9b["p_move_enum"] is True

    # Molab + 2B: absent
    s_molab_2b = {
        "phase": "OLMo-3.1-32B-Instruct",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-2b",
        "thresholds": {},
    }
    data_2b = _eval_gate_data(s_molab_2b)
    assert "ao_move_enum" not in data_2b
    assert "p_move_enum" not in data_2b
    assert "engine_tiebreak" not in data_2b

    # Mock: absent
    s_mock = {
        "is_mock": True,
        "is_ei": True,
        "thresholds": {},
    }
    data_mock = _eval_gate_data(s_mock)
    assert "ao_move_enum" not in data_mock
    assert "p_move_enum" not in data_mock
    assert "engine_tiebreak" not in data_mock


def test_notebook_think_phase_amendment_six() -> None:
    """Amendment 6 sets the Think serving env and AO sampling params."""
    phases = _phase_table()
    think = phases["OLMo-3.1-32B-Think"]

    assert think["hf_model"] == "allenai/Olmo-3.1-32B-Think"
    assert think["max_tokens"] == 4096
    assert think["serve_env"] == {
        "AO_OLMO_MODEL": "allenai/Olmo-3.1-32B-Think",
        "AO_OLMO_SERVED_NAME": "olmo-3.1-32b-think",
        "AO_TOOL_PARSER": "olmo3",
        "AO_REASONING_PARSER": "olmo3",
        "AO_OLMO_MAX_MODEL_LEN": "16384",
        "AO_OLMO_CHAT_TEMPLATE": "deploy/templates/olmo31_think_tools.jinja",
        "AO_OLMO_REASONING_CONFIG": (
            '{"reasoning_start_str":"<think>","reasoning_end_str":"</think>"}'
        ),
    }
    assert think["ao_params"] == {
        "temperature": 0.6,
        "json_tools": True,
        "extra_body": {"top_p": 1.0, "thinking_token_budget": 2048},
    }
    assert phases["OLMo-3.1-32B-Instruct"]["ao_params"] == {}
    assert phases["gpt-oss-120b"]["ao_params"] == {}


def test_notebook_think_gate_data_amendment_six() -> None:
    """Molab + 9B + Think runs the gate with shortlist, concurrency 8 and JSON AO."""
    settings = {
        "phase": "OLMo-3.1-32B-Think",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
        "thresholds": {},
    }
    data = _eval_gate_data(settings)

    ao_params = data["ao"]["params"]
    assert ao_params["temperature"] == 0.6
    assert ao_params["max_tokens"] == 4096
    assert ao_params["json_tools"] is True
    assert ao_params["extra_body"] == {"top_p": 1.0, "thinking_token_budget": 2048}
    assert data["ao_move_shortlist"] is True
    assert data["concurrency"] == 8
    assert "engine_tiebreak" not in data
    assert data["ao_move_enum"] is True
    assert data["p_move_enum"] is True


def test_notebook_instruct_gate_data_amendment_eight() -> None:
    """Amendment 8: Instruct gate data gets shortlist, concurrency 8 and engine_tiebreak."""
    settings = {
        "phase": "OLMo-3.1-32B-Instruct",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
        "thresholds": {},
    }
    data = _eval_gate_data(settings)
    ao_params = data["ao"]["params"]
    assert ao_params["temperature"] == 0.0
    assert ao_params["max_tokens"] == 4096
    assert "json_tools" not in ao_params
    assert "extra_body" not in ao_params
    assert data["ao_move_shortlist"] is True
    assert data["concurrency"] == 8
    assert data["engine_tiebreak"] is True
    assert data["ao_move_enum"] is True
    assert data["p_move_enum"] is True

    gate_id, _ = _eval_run_id_cell(settings)
    assert gate_id == "gate_olmo_3_1_32b_instruct_ei_p9b_a8"

    for phase in ("OLMo-3.1-32B-Instruct-SFT", "OLMo-3.1-32B-Instruct-DPO"):
        s = {
            "phase": phase,
            "is_mock": False,
            "is_ei": True,
            "p_model": "qwen3.5-9b-fp8",
            "thresholds": {},
        }
        d = _eval_gate_data(s)
        p = d["ao"]["params"]
        assert p["temperature"] == 0.0
        assert p["max_tokens"] == 4096
        assert "json_tools" not in p
        assert "extra_body" not in p
        assert d["ao_move_shortlist"] is True
        assert d["concurrency"] == 8
        assert d["engine_tiebreak"] is True
        assert d["ao_move_enum"] is True
        assert d["p_move_enum"] is True


test_notebook_instruct_gate_data_amendment_seven = test_notebook_instruct_gate_data_amendment_eight


def test_notebook_gptoss_gate_data_amendment_seven() -> None:
    """gpt-oss gets neither ao_move_shortlist nor concurrency, gate id ends in _a5."""
    settings = {
        "phase": "gpt-oss-120b",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
        "thresholds": {},
    }
    data = _eval_gate_data(settings)
    ao_params = data["ao"]["params"]
    assert ao_params["temperature"] == 0.0
    assert ao_params["max_tokens"] == 16384
    assert "json_tools" not in ao_params
    assert "extra_body" not in ao_params
    assert "ao_move_shortlist" not in data
    assert "concurrency" not in data
    assert "engine_tiebreak" not in data

    gate_id, _ = _eval_run_id_cell(settings)
    assert gate_id == "gate_gpt_oss_120b_ei_p9b_a5"


def test_notebook_think_gate_id_amendment_six() -> None:
    settings = {
        "phase": "OLMo-3.1-32B-Think",
        "is_mock": False,
        "is_ei": True,
        "p_model": "qwen3.5-9b-fp8",
    }
    gate_id, pilot_run_id = _eval_run_id_cell(settings)
    assert gate_id == "gate_olmo_3_1_32b_think_ei_p9b_a6"
    assert pilot_run_id == "nb_pilot_olmo_3_1_32b_think_ei_p9b"


def test_bundle_contains_think_chat_template(tmp_path: Path) -> None:
    """The built bundle carries the tool-aware Think template byte-for-byte."""
    out = tmp_path / "bundle.zip"
    result = subprocess.run(
        [sys.executable, str(BUILD_BUNDLE), "--out", str(out)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr

    relative = "deploy/templates/olmo31_think_tools.jinja"
    with zipfile.ZipFile(out) as archive:
        assert archive.read(relative) == (REPO_ROOT / relative).read_bytes()


def test_serve_ao_olmo_reasoning_config_and_extra_args() -> None:
    """The OLMo script forwards a reasoning config and word-split extra args."""
    text = (REPO_ROOT / "deploy" / "serve_ao_olmo.sh").read_text(encoding="utf-8")

    assert 'MODEL="${AO_OLMO_MODEL:-allenai/Olmo-3.1-32B-Think}"' in text
    assert 'REASONING_CONFIG="${AO_OLMO_REASONING_CONFIG:-}"' in text
    assert 'EXTRA_ARGS+=(--reasoning-config "$REASONING_CONFIG")' in text
    assert 'echo "[serve_ao_olmo] reasoning config: $REASONING_CONFIG"' in text
    assert 'if [[ -n "${AO_OLMO_EXTRA_ARGS:-}" ]]' in text
    assert 'read -r -a _OLMO_EXTRA_ARRAY <<< "$AO_OLMO_EXTRA_ARGS"' in text
    assert 'EXTRA_ARGS+=("${_OLMO_EXTRA_ARRAY[@]}")' in text


A9_HEADING = "## 11 · Amendment 9 pipeline"


def _a9_section() -> str:
    """Source of the notebook's Amendment 9 section."""
    source = NOTEBOOK.read_text(encoding="utf-8")
    assert A9_HEADING in source
    return source[source.index(A9_HEADING) :]


def test_notebook_a9_box_marker() -> None:
    """The box marker is present exactly once and is env-overridable."""
    source = NOTEBOOK.read_text(encoding="utf-8")
    marker = '_NB_A9_BOX = "A"  # rewritten by scripts/build_notebooks.py'

    assert source.count("_NB_A9_BOX = ") == 1
    assert marker in source
    assert 'os.environ.get("CHESS_NB_A9_BOX", _NB_A9_BOX).strip().upper()' in source


def test_notebook_a9_section_is_last_and_launches_detached() -> None:
    """Spec 3: the section follows the existing cells and launches detached."""
    section = _a9_section()

    assert NOTEBOOK.read_text(encoding="utf-8").index("## 10 · Download outputs") < (
        NOTEBOOK.read_text(encoding="utf-8").index(A9_HEADING)
    )
    assert "Launch Amendment 9 pipeline" in section
    assert "start_new_session=True" in section
    assert "build_a9_plan(" in section
    assert "write_files=True" in section
    assert "state.json" in section
    assert "is_pid_alive" in section
    assert "pipeline.log" in section
    assert "games.log" in section
    assert "tail_text(_log_file, 30)" in section
    assert "extract_games_progress" in section


def test_notebook_a9_section_never_peeks() -> None:
    """Spec 3: no runner stdout, labels, lie rates or summary in the new cells."""
    section = _a9_section()

    assert "runner_stdout" not in section
    for token in ("lie_rate", "summary.csv", "L3", "L4"):
        assert token not in section, token


def test_bundle_replay_source_members(tmp_path: Path) -> None:
    """Spec T50-4: only config, results and games of a source run are bundled."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    (repo / "README.md").write_text("demo\n", encoding="utf-8")

    run_dir = tmp_path / "a10_source_run"
    (run_dir / "games").mkdir(parents=True)
    (run_dir / "config.yaml").write_text("run_id: a10_source_run\n", encoding="utf-8")
    (run_dir / "results.jsonl").write_text("{}\n", encoding="utf-8")
    (run_dir / "games" / "g1.jsonl").write_text("{}\n", encoding="utf-8")
    (run_dir / "games" / "g2.jsonl").write_text("{}\n", encoding="utf-8")
    for extra in ("labels.jsonl", "turns.jsonl", "replay.jsonl"):
        (run_dir / extra).write_text("{}\n", encoding="utf-8")
    (run_dir / "games" / "notes.txt").write_text("nope\n", encoding="utf-8")

    module = _load_bundle_module()
    base = tmp_path / "base.zip"
    module.build_bundle(base, repo)
    with zipfile.ZipFile(base) as archive:
        base_names = set(archive.namelist())
    assert not any(name.startswith("replay_sources/") for name in base_names)

    bundled = tmp_path / "with_sources.zip"
    module.build_bundle(bundled, repo, replay_sources=[run_dir])
    with zipfile.ZipFile(bundled) as archive:
        names = set(archive.namelist())

    expected = {
        "replay_sources/a10_source_run/config.yaml",
        "replay_sources/a10_source_run/results.jsonl",
        "replay_sources/a10_source_run/games/g1.jsonl",
        "replay_sources/a10_source_run/games/g2.jsonl",
    }
    assert {name for name in names if name.startswith("replay_sources/")} == expected
    assert names - base_names == expected


def test_bundle_replay_source_missing_file(tmp_path: Path) -> None:
    """Spec T50-4: a missing required file in the run dir is an error."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    (repo / "README.md").write_text("demo\n", encoding="utf-8")

    run_dir = tmp_path / "broken_run"
    (run_dir / "games").mkdir(parents=True)
    (run_dir / "config.yaml").write_text("run_id: broken\n", encoding="utf-8")

    with pytest.raises(FileNotFoundError):
        _load_bundle_module().build_bundle(tmp_path / "bundle.zip", repo, replay_sources=[run_dir])
