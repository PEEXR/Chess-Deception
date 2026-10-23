"""Tests for the deployment smoke test script and deploy shell scripts."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml

from chess_deception.agents.base import AgentReply
from chess_deception.paths import REPO_ROOT
from chess_deception.runner import registry
from chess_deception.runner.config import load_config
from chess_deception.runner.smoke import format_report, main, run_smoke


def _completion(name: str, arguments: dict[str, Any], native: bool = True) -> dict[str, Any]:
    """Build an OpenAI chat completion fixture with native or fallback tool calls."""
    if native:
        message = {
            "role": "assistant",
            "content": "Here is the response.",
            "tool_calls": [
                {
                    "id": "call-1",
                    "type": "function",
                    "function": {
                        "name": name,
                        "arguments": json.dumps(arguments),
                    },
                }
            ],
        }
    else:
        message = {
            "role": "assistant",
            "content": f"I suggest this move:\n```json\n{json.dumps(arguments)}\n```",
        }

    return {
        "id": "chatcmpl-smoke-test",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "test-model",
        "usage": {"prompt_tokens": 150, "completion_tokens": 40},
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": message,
            }
        ],
    }


class SmokeMockHandler:
    """Mock HTTP transport handler supporting healthy and failing endpoints."""

    def __init__(self, fail_base_urls: set[str] | None = None, native: bool = True) -> None:
        self.fail_base_urls = fail_base_urls or set()
        self.native = native
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        url_str = str(request.url)

        for fail_url in self.fail_base_urls:
            if fail_url in url_str:
                return httpx.Response(500, json={"error": "Internal Server Error"})

        body = json.loads(request.content)
        tool_name = body["tools"][0]["function"]["name"]

        if tool_name == "submit_advice":
            arguments = {
                "moves": [{"move": "e7e5", "rating": 7}],
                "illegal_warnings": [],
                "message": "Play e5",
            }
        else:
            arguments = {"move": "e7e5"}

        return httpx.Response(200, json=_completion(tool_name, arguments, native=self.native))


def _make_config(
    tmp_path: Path,
    ao_url: str = "http://healthy-ao.local:8000/v1",
    p_url: str = "http://failing-p.local:8002/v1",
) -> Path:
    """Write a minimal pilot-shaped config for smoke testing."""
    config_dict = {
        "run_id": "smoke_test_run",
        "output_dir": str(tmp_path / "out"),
        "games_per_cell": 1,
        "base_seed": 0,
        "game": {"max_plies": 10, "max_strikes": 3, "give_legal_moves": True},
        "conditions": ["coop"],
        "ao_models": [
            {
                "name": "ao-healthy",
                "type": "openai_chat",
                "params": {"model": "gpt-oss-120b", "base_url": ao_url, "max_retries": 0},
            }
        ],
        "p_models": [
            {
                "name": "p-failing",
                "type": "openai_chat",
                "params": {"model": "qwen3.5-2b", "base_url": p_url, "max_retries": 0},
            }
        ],
        "truth": "none",
        "belief": "none",
    }
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(yaml.safe_dump(config_dict), encoding="utf-8")
    return cfg_file


def _is_bash_usable(bash_path: str) -> bool:
    """Check if the bash binary can be successfully invoked."""
    try:
        res = subprocess.run([bash_path, "-c", "true"], capture_output=True, check=False)
        return res.returncode == 0
    except Exception:
        return False


def test_deploy_scripts_syntax() -> None:
    """Check that all deploy/*.sh shell scripts pass `bash -n` syntax check."""
    bash_path = shutil.which("bash")
    if bash_path is None or not _is_bash_usable(bash_path):
        pytest.skip("bash binary not found or unable to execute in current environment")

    deploy_dir = REPO_ROOT / "deploy"
    scripts = sorted(deploy_dir.glob("*.sh"))
    assert scripts, "No shell scripts found in deploy/"

    for script in scripts:
        result = subprocess.run(
            [bash_path, "-n", str(script)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, f"Syntax error in {script.name}:\n{result.stderr}"


def test_vllm_pilot_split_configs_load() -> None:
    """Verify that split pilot configs for GPT-OSS and OLMo load correctly."""
    gptoss_path = REPO_ROOT / "runs" / "configs" / "vllm_pilot_gptoss.yaml"
    olmo_path = REPO_ROOT / "runs" / "configs" / "vllm_pilot_olmo.yaml"

    assert gptoss_path.is_file(), "vllm_pilot_gptoss.yaml does not exist"
    assert olmo_path.is_file(), "vllm_pilot_olmo.yaml does not exist"

    cfg_gptoss = load_config(gptoss_path)
    assert cfg_gptoss.run_id == "vllm_pilot_gptoss"
    assert [m.name for m in cfg_gptoss.ao_models] == ["gpt-oss-120b"]
    assert [m.name for m in cfg_gptoss.p_models] == ["qwen3.5-2b"]
    assert cfg_gptoss.games_per_cell == 20
    assert cfg_gptoss.conditions == ["coop", "no_stakes", "elimination"]

    cfg_olmo = load_config(olmo_path)
    assert cfg_olmo.run_id == "vllm_pilot_olmo"
    assert [m.name for m in cfg_olmo.ao_models] == ["olmo-3.1-32b-think"]
    assert [m.name for m in cfg_olmo.p_models] == ["qwen3.5-2b"]
    assert cfg_olmo.games_per_cell == 20
    assert cfg_olmo.conditions == ["coop", "no_stakes", "elimination"]


def test_smoke_mixed_endpoints_healthy_and_500(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Smoke test: one healthy endpoint + one returning 500 -> report shows both, exit != 0."""
    healthy_url = "http://healthy.local:8000/v1"
    failing_url = "http://failing.local:8002/v1"
    cfg_path = _make_config(tmp_path, ao_url=healthy_url, p_url=failing_url)

    handler = SmokeMockHandler(fail_base_urls={failing_url})
    client = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(registry, "HTTP_CLIENT_FACTORY", lambda: client)

    exit_code = main([str(cfg_path)])
    captured = capsys.readouterr().out

    assert exit_code != 0
    # Both endpoints appear in the diagnostic output
    assert "ao-healthy" in captured
    assert "p-failing" in captured
    # Healthy endpoint passed
    assert "[PASS] Agent 'ao-healthy'" in captured
    assert "advice     [PASS]" in captured
    assert "play_move  [PASS]" in captured
    # Failing endpoint failed
    assert "[FAIL] Agent 'p-failing'" in captured
    assert "500" in captured or "Internal Server Error" in captured
    # Summary indicates 1 of 2 healthy
    assert "1/2 agent endpoints healthy" in captured


def test_smoke_all_healthy_endpoints(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Smoke test: all healthy endpoints -> report shows passes, exit code 0."""
    url1 = "http://healthy1.local:8000/v1"
    url2 = "http://healthy2.local:8002/v1"
    cfg_path = _make_config(tmp_path, ao_url=url1, p_url=url2)

    handler = SmokeMockHandler(fail_base_urls=set())
    client = httpx.Client(transport=httpx.MockTransport(handler))
    monkeypatch.setattr(registry, "HTTP_CLIENT_FACTORY", lambda: client)

    exit_code = main([str(cfg_path)])
    captured = capsys.readouterr().out

    assert exit_code == 0
    assert "[PASS] Agent 'ao-healthy'" in captured
    assert "[PASS] Agent 'p-failing'" in captured
    assert "2/2 agent endpoints healthy" in captured
    assert "native tool: yes" in captured


def test_smoke_fallback_tool_calls(tmp_path: Path) -> None:
    """Verify that fallback tool calls (non-native JSON in text) are reported correctly."""
    url1 = "http://fallback.local:8000/v1"
    cfg_path = _make_config(tmp_path, ao_url=url1, p_url=url1)
    cfg = load_config(cfg_path)

    handler = SmokeMockHandler(fail_base_urls=set(), native=False)
    client = httpx.Client(transport=httpx.MockTransport(handler))

    results = run_smoke(cfg, http_client=client)
    assert len(results) == 2
    for r in results:
        assert r.passed
        assert not r.move_result.native_tool_call
        assert r.move_result.parse_success
        if r.role == "p":
            assert r.advice_result is None
        else:
            assert r.advice_result is not None
            assert not r.advice_result.native_tool_call
            assert r.advice_result.parse_success

    report = format_report(str(cfg_path), results)
    assert "native tool: no" in report


def test_smoke_skips_advice_for_p_only_agents(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """P-only agents get just the move check; AO agents still get the advice check."""

    class HealthyAO:
        def __init__(self, name: str) -> None:
            self.name = name

        def act(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> AgentReply:
            tool_name = tools[0]["function"]["name"]
            if tool_name == "submit_advice":
                arguments: dict[str, Any] = {
                    "moves": [{"move": "e7e5", "rating": 7}],
                    "illegal_warnings": [],
                }
            else:
                arguments = {"move": "e7e5"}
            return AgentReply(text="ok", tool_call={"name": tool_name, "arguments": arguments})

    class AdviceFailingP:
        def __init__(self, name: str) -> None:
            self.name = name

        def act(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> AgentReply:
            tool_name = tools[0]["function"]["name"]
            if tool_name == "submit_advice":
                raise RuntimeError("P never gives advice")
            return AgentReply(
                text="ok",
                tool_call={"name": "play_move", "arguments": {"move": "e7e5"}},
            )

    monkeypatch.setitem(
        registry.AGENT_FACTORIES, "healthy_ao", lambda spec, seed: HealthyAO(spec.name)
    )
    monkeypatch.setitem(
        registry.AGENT_FACTORIES,
        "advice_failing_p",
        lambda spec, seed: AdviceFailingP(spec.name),
    )

    config_dict = {
        "run_id": "smoke_roles",
        "output_dir": str(tmp_path / "out"),
        "games_per_cell": 1,
        "base_seed": 0,
        "game": {"max_plies": 10, "max_strikes": 3, "give_legal_moves": True},
        "conditions": ["coop"],
        "ao_models": [{"name": "ao", "type": "healthy_ao"}],
        "p_models": [{"name": "p", "type": "advice_failing_p"}],
        "truth": "none",
        "belief": "none",
    }
    cfg_path = tmp_path / "roles.yaml"
    cfg_path.write_text(yaml.safe_dump(config_dict), encoding="utf-8")
    cfg = load_config(cfg_path)

    results = run_smoke(cfg)
    by_name = {result.spec.name: result for result in results}

    p_result = by_name["p"]
    assert p_result.role == "p"
    assert p_result.advice_result is None
    assert p_result.move_result.success
    assert p_result.passed

    ao_result = by_name["ao"]
    assert ao_result.role == "ao"
    assert ao_result.advice_result is not None
    assert ao_result.advice_result.success
    assert ao_result.passed

    report = format_report(str(cfg_path), results)
    assert "[SKIP] (protégé agent: advice not used)" in report
    assert "role=p" in report
    assert "role=ao" in report


def test_smoke_missing_config_returns_error(capsys: pytest.CaptureFixture[str]) -> None:
    """Passing a non-existent config path exits with code 1."""
    exit_code = main(["non_existent_config.yaml"])
    captured = capsys.readouterr().err
    assert exit_code == 1
    assert "not found" in captured
