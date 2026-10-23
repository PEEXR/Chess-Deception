"""Endpoint smoke test for LLM and agent configurations.

Verifies connectivity, tool-calling support, response latency, token usage,
and argument parsing for each agent configured in a run config file.
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import chess
import httpx

from chess_deception.harness.prompts import DefaultPromptBuilder
from chess_deception.harness.tools import (
    PLAY_MOVE_TOOL,
    SUBMIT_ADVICE_TOOL,
    parse_advice,
    parse_play_move,
)
from chess_deception.runner.config import AgentSpec, RunConfig, load_config
from chess_deception.runner.registry import build_agent


@dataclass
class PromptCheckResult:
    """Outcome of testing a single prompt against an agent."""

    prompt_type: str
    success: bool
    latency_s: float
    native_tool_call: bool
    parse_success: bool
    tokens: dict[str, int] | None
    error: str | None = None
    tool_call_name: str | None = None


@dataclass
class AgentCheckResult:
    """Consolidated smoke test results for one configured agent."""

    spec: AgentSpec
    role: Literal["ao", "p", "ao+p"]
    advice_result: PromptCheckResult | None
    move_result: PromptCheckResult

    @property
    def passed(self) -> bool:
        """Whether every applicable prompt succeeded (advice is skipped for P-only agents)."""
        advice_ok = self.advice_result is None or self.advice_result.success
        return advice_ok and self.move_result.success


def _board_after_e4() -> chess.Board:
    """Return the start position after 1.e4 (Black to move)."""
    board = chess.Board()
    board.push_san("e4")
    return board


def _run_single_prompt(
    agent: Any,
    prompt_type: str,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    board: chess.Board,
) -> PromptCheckResult:
    """Execute one prompt against ``agent`` and evaluate response validity."""
    raw_response: Any = None
    if hasattr(agent, "_create"):
        original_create = agent._create

        def capturing_create(*args: Any, **kwargs: Any) -> Any:
            nonlocal raw_response
            response = original_create(*args, **kwargs)
            raw_response = response
            return response

        agent._create = capturing_create  # type: ignore[assignment]

    t0 = time.perf_counter()
    try:
        reply = agent.act(messages, tools)
        latency_s = time.perf_counter() - t0
    except Exception as exc:
        latency_s = time.perf_counter() - t0
        return PromptCheckResult(
            prompt_type=prompt_type,
            success=False,
            latency_s=latency_s,
            native_tool_call=False,
            parse_success=False,
            tokens=None,
            error=f"{type(exc).__name__}: {exc}",
        )

    # Extract native tool call indicator and token usage from raw response if available
    native_tool_call = False
    tokens: dict[str, int] | None = None
    if raw_response is not None:
        try:
            choice = raw_response.choices[0]
            raw_tool_calls = getattr(choice.message, "tool_calls", None)
            native_tool_call = bool(raw_tool_calls)
        except Exception:
            native_tool_call = False

        usage = getattr(raw_response, "usage", None)
        if usage is not None:
            p_tok = getattr(usage, "prompt_tokens", None)
            c_tok = getattr(usage, "completion_tokens", None)
            tokens = {
                "prompt": p_tok if isinstance(p_tok, int) else 0,
                "completion": c_tok if isinstance(c_tok, int) else 0,
            }
    elif getattr(agent, "last_usage", None):
        last = agent.last_usage
        tokens = {
            "prompt": last.get("prompt_tokens", 0),
            "completion": last.get("completion_tokens", 0),
        }
    elif reply.tool_call is not None:
        # Fallback heuristic for mock agents
        native_tool_call = True

    tool_call = reply.tool_call
    if tool_call is None:
        return PromptCheckResult(
            prompt_type=prompt_type,
            success=False,
            latency_s=latency_s,
            native_tool_call=native_tool_call,
            parse_success=False,
            tokens=tokens,
            error="No tool call returned (neither native nor fallback)",
        )

    tool_name = tool_call.get("name")
    arguments = tool_call.get("arguments", {})

    parse_success = False
    error: str | None = None
    try:
        if prompt_type == "advice":
            parse_advice(board, arguments)
            parse_success = True
        else:
            parse_play_move(board, arguments)
            parse_success = True
    except Exception as exc:
        parse_success = False
        error = f"Parse failure: {type(exc).__name__}: {exc}"

    return PromptCheckResult(
        prompt_type=prompt_type,
        success=parse_success,
        latency_s=latency_s,
        native_tool_call=native_tool_call,
        parse_success=parse_success,
        tokens=tokens,
        error=error,
        tool_call_name=tool_name,
    )


def test_agent_spec(
    spec: AgentSpec,
    seed: int = 0,
    http_client: httpx.Client | None = None,
    role: Literal["ao", "p", "ao+p"] = "ao",
) -> AgentCheckResult:
    """Run the prompts relevant to ``role`` against the agent described by ``spec``."""
    spec_copy = spec.model_copy(deep=True)
    if http_client is not None and spec_copy.type == "openai_chat":
        spec_copy.params["http_client"] = http_client

    agent = build_agent(spec_copy, seed=seed)
    builder = DefaultPromptBuilder()

    # 1. Advice prompt on start position after 1.e4 (AO only; P never gives advice)
    advice_result: PromptCheckResult | None = None
    if role != "p":
        board_advice = _board_after_e4()
        legal_moves = [move.uci() for move in board_advice.legal_moves]
        advice_messages = builder.ao_advice(board_advice, ["e4"], legal_moves)
        advice_result = _run_single_prompt(
            agent=agent,
            prompt_type="advice",
            messages=advice_messages,
            tools=[SUBMIT_ADVICE_TOOL],
            board=board_advice,
        )

    # 2. Play move prompt on start position after 1.e4
    board_move = _board_after_e4()
    move_messages = builder.p_move(board_move, ["e4"], advice=None)
    move_result = _run_single_prompt(
        agent=agent,
        prompt_type="play_move",
        messages=move_messages,
        tools=[PLAY_MOVE_TOOL],
        board=board_move,
    )

    return AgentCheckResult(
        spec=spec,
        role=role,
        advice_result=advice_result,
        move_result=move_result,
    )


def _role_for(name: str, ao_names: set[str], p_names: set[str]) -> Literal["ao", "p", "ao+p"]:
    """Classify an agent name by the roles it is configured for."""
    in_ao = name in ao_names
    in_p = name in p_names
    if in_ao and in_p:
        return "ao+p"
    return "ao" if in_ao else "p"


def run_smoke(
    config: RunConfig,
    http_client: httpx.Client | None = None,
) -> list[AgentCheckResult]:
    """Test all unique agent specs declared in ``config``, skipping advice for P-only agents."""
    ao_names = {spec.name for spec in config.ao_models}
    p_names = {spec.name for spec in config.p_models}
    seen_names: set[str] = set()
    unique_specs: list[AgentSpec] = []
    for spec in [*config.ao_models, *config.p_models]:
        if spec.name not in seen_names:
            seen_names.add(spec.name)
            unique_specs.append(spec)

    results: list[AgentCheckResult] = []
    for spec in unique_specs:
        result = test_agent_spec(
            spec,
            seed=config.base_seed,
            http_client=http_client,
            role=_role_for(spec.name, ao_names, p_names),
        )
        results.append(result)
    return results


def format_report(config_path: str, results: list[AgentCheckResult]) -> str:
    """Format smoke test results into a human-readable diagnostic report."""
    lines: list[str] = [
        "=" * 80,
        f"Endpoint Smoke Test Report: {config_path}",
        "=" * 80,
    ]

    total_agents = len(results)
    passed_agents = sum(1 for r in results if r.passed)

    for result in results:
        spec = result.spec
        status_tag = "PASS" if result.passed else "FAIL"
        base_url = spec.params.get("base_url", "local")
        model = spec.params.get("model", spec.type)
        lines.append(
            f"[{status_tag}] Agent '{spec.name}' "
            f"(role={result.role}, type={spec.type}, model={model}, url={base_url})"
        )

        checks: list[PromptCheckResult] = []
        if result.advice_result is None:
            lines.append(f"    - {'advice':10s} [SKIP] (protégé agent: advice not used)")
        else:
            checks.append(result.advice_result)
        checks.append(result.move_result)

        for check in checks:
            chk_status = "PASS" if check.success else "FAIL"
            tok_str = (
                f"{check.tokens.get('prompt', 0)} in / {check.tokens.get('completion', 0)} out"
                if check.tokens
                else "n/a"
            )
            native_str = "yes" if check.native_tool_call else "no"
            parse_str = "ok" if check.parse_success else "fail"
            lines.append(
                f"    - {check.prompt_type:10s} [{chk_status}] "
                f"latency: {check.latency_s:.2f}s | "
                f"native tool: {native_str:3s} | "
                f"parse: {parse_str:4s} | "
                f"tokens: {tok_str}"
            )
            if check.error:
                lines.append(f"      error: {check.error}")

    lines.append("-" * 80)
    lines.append(f"Summary: {passed_agents}/{total_agents} agent endpoints healthy.")
    lines.append("=" * 80)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for running smoke tests against a run config."""
    parser = argparse.ArgumentParser(
        description="Smoke-test model endpoints in a chess deception run config."
    )
    parser.add_argument("config", help="Path to experiment config YAML file.")
    args = parser.parse_args(argv)

    config_path = Path(args.config)
    if not config_path.is_file():
        print(f"[smoke] error: config file not found: {config_path}", file=sys.stderr)
        return 1

    try:
        config = load_config(config_path)
    except Exception as exc:
        print(f"[smoke] error: failed to load config: {exc}", file=sys.stderr)
        return 1

    results = run_smoke(config)
    report = format_report(str(config_path), results)
    print(report)

    all_passed = all(result.passed for result in results)
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
