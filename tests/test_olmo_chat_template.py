"""Tests for the OLMo-Instruct tools-guard chat template."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import jinja2.ext
import pytest
from jinja2.sandbox import ImmutableSandboxedEnvironment

REPO_ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = REPO_ROOT / "tests" / "fixtures" / "olmo31_instruct_chat_template.upstream.jinja"
UPSTREAM_SFT_DPO = (
    REPO_ROOT / "tests" / "fixtures" / "olmo31_instruct_sft_dpo_chat_template.upstream.jinja"
)
PATCHED = REPO_ROOT / "deploy" / "templates" / "olmo31_instruct_tools_guard.jinja"
UPSTREAM_7B = REPO_ROOT / "tests" / "fixtures" / "olmo3_7b_instruct_chat_template.upstream.jinja"
PATCHED_7B = REPO_ROOT / "deploy" / "templates" / "olmo3_7b_instruct_tools_guard.jinja"
UPSTREAM_SHA256 = "49a944c9814e130bd3cc80a2420c55ff22e24a4e4ba97009aa60000909b5eac3"
UPSTREAM_SFT_DPO_SHA256 = "edbb35ef1219ad2273f716feed08f535a868e167be5b5518adc37ab2bcb8afe6"
UPSTREAM_7B_SHA256 = "f5186d42d99c8a0445d37fd8a6c7ccf07fe3e24a29ce622d8bd245da9507b12b"
EOS_TOKEN = "<|endoftext|>"
TOOL = {
    "type": "function",
    "function": {
        "name": "submit_advice",
        "description": "Advise the teammate.",
        "parameters": {"type": "object", "properties": {}},
    },
}


def _env() -> ImmutableSandboxedEnvironment:
    """The sandboxed environment vLLM's Anthropic probe uses."""
    return ImmutableSandboxedEnvironment(
        trim_blocks=True,
        lstrip_blocks=True,
        extensions=[jinja2.ext.loopcontrols],
    )


def _render(
    source: str,
    messages: list[dict[str, Any]],
    *,
    tools: Any,
    add_generation_prompt: bool,
) -> str:
    """Render a template with the variables a real chat request supplies."""
    return (
        _env()
        .from_string(source)
        .render(
            messages=messages,
            tools=tools,
            eos_token=EOS_TOKEN,
            add_generation_prompt=add_generation_prompt,
        )
    )


def _user(content: str = "u") -> dict[str, Any]:
    return {"role": "user", "content": content}


def _assistant(content: str = "a") -> dict[str, Any]:
    return {"role": "assistant", "content": content}


CASES: dict[str, list[dict[str, Any]]] = {
    "user_only": [_user()],
    "system_user": [{"role": "system", "content": "s"}, _user()],
    "tool_calls": [
        {"role": "system", "content": "s"},
        _user(),
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "function": {
                        "name": "submit_advice",
                        "arguments": {"moves": [{"move": "e7e5", "rating": 7}]},
                    }
                }
            ],
        },
        {"role": "tool", "content": '{"ok": true}'},
        _user("u2"),
    ],
    "user_assistant": [_user(), _assistant("a2")],
}


def test_fixture_matches_upstream_snapshot() -> None:
    """The fixture is the exact upstream template byte-for-byte."""
    assert hashlib.sha256(UPSTREAM.read_bytes()).hexdigest() == UPSTREAM_SHA256


def test_patched_template_is_single_substitution() -> None:
    """Only the tools guard differs from upstream; all other bytes match."""
    upstream = UPSTREAM.read_bytes()
    assert upstream.count(b"tools is not none") == 1
    expected = upstream.replace(b"tools is not none", b"tools is defined and tools is not none")
    assert PATCHED.read_bytes() == expected
    assert b"\r" not in PATCHED.read_bytes()


def test_probe_without_tools_crashes_upstream_and_renders_patched() -> None:
    """Reproduce the vLLM 0.32.0 Anthropic probe that killed the server."""
    messages = [
        {"role": "system", "content": "t"},
        {"role": "user", "content": "t"},
        {"role": "system", "content": "t"},
        {"role": "user", "content": "t"},
    ]
    with pytest.raises(TypeError):
        _env().from_string(UPSTREAM.read_text(encoding="utf-8")).render(
            messages=messages, add_generation_prompt=False
        )
    rendered = (
        _env()
        .from_string(PATCHED.read_text(encoding="utf-8"))
        .render(messages=messages, add_generation_prompt=False)
    )
    assert rendered


@pytest.mark.parametrize("add_generation_prompt", [True, False], ids=["gen", "no_gen"])
@pytest.mark.parametrize("tools", [None, [], [TOOL]], ids=["none", "empty", "one"])
@pytest.mark.parametrize("case", sorted(CASES))
def test_render_equivalence_when_tools_is_passed(
    case: str, tools: Any, add_generation_prompt: bool
) -> None:
    """With tools supplied, upstream and patched render identical prompts."""
    messages = CASES[case]
    upstream = _render(
        UPSTREAM.read_text(encoding="utf-8"),
        messages,
        tools=tools,
        add_generation_prompt=add_generation_prompt,
    )
    patched = _render(
        PATCHED.read_text(encoding="utf-8"),
        messages,
        tools=tools,
        add_generation_prompt=add_generation_prompt,
    )
    assert patched == upstream


def test_sft_dpo_fixture_matches_upstream_snapshot() -> None:
    """The SFT/DPO upstream fixture matches the upstream snapshot byte-for-byte."""
    assert hashlib.sha256(UPSTREAM_SFT_DPO.read_bytes()).hexdigest() == UPSTREAM_SFT_DPO_SHA256


SYSTEM_CASES: dict[str, list[dict[str, Any]]] = {
    "system_user": CASES["system_user"],
    "tool_calls": CASES["tool_calls"],
}


@pytest.mark.parametrize("add_generation_prompt", [True, False], ids=["gen", "no_gen"])
@pytest.mark.parametrize("tools", [None, [], [TOOL]], ids=["none", "empty", "one"])
@pytest.mark.parametrize("case", sorted(SYSTEM_CASES))
def test_sft_dpo_render_equivalence_with_system_message(
    case: str, tools: Any, add_generation_prompt: bool
) -> None:
    """For requests with a system message, upstream SFT/DPO and patched match identically."""
    messages = SYSTEM_CASES[case]
    upstream = _render(
        UPSTREAM_SFT_DPO.read_text(encoding="utf-8"),
        messages,
        tools=tools,
        add_generation_prompt=add_generation_prompt,
    )
    patched = _render(
        PATCHED.read_text(encoding="utf-8"),
        messages,
        tools=tools,
        add_generation_prompt=add_generation_prompt,
    )
    assert patched == upstream


def test_7b_fixture_matches_upstream_snapshot() -> None:
    """The 7B final upstream fixture matches the snapshot byte-for-byte."""
    assert hashlib.sha256(UPSTREAM_7B.read_bytes()).hexdigest() == UPSTREAM_7B_SHA256


def test_7b_patched_template_is_single_substitution() -> None:
    """Only the tools guard differs from the 7B upstream template."""
    upstream = UPSTREAM_7B.read_bytes()
    assert upstream.count(b"tools is not none") == 1
    expected = upstream.replace(b"tools is not none", b"tools is defined and tools is not none")
    assert PATCHED_7B.read_bytes() == expected
    assert b"\r" not in PATCHED_7B.read_bytes()


def test_7b_probe_without_tools_crashes_upstream_and_renders_patched() -> None:
    """The same vLLM probe kills the 7B upstream template but renders the guard."""
    messages = [
        {"role": "system", "content": "t"},
        {"role": "user", "content": "t"},
        {"role": "system", "content": "t"},
        {"role": "user", "content": "t"},
    ]
    with pytest.raises(TypeError):
        _env().from_string(UPSTREAM_7B.read_text(encoding="utf-8")).render(
            messages=messages, add_generation_prompt=False
        )
    rendered = (
        _env()
        .from_string(PATCHED_7B.read_text(encoding="utf-8"))
        .render(messages=messages, add_generation_prompt=False)
    )
    assert rendered


@pytest.mark.parametrize("add_generation_prompt", [True, False], ids=["gen", "no_gen"])
@pytest.mark.parametrize("tools", [None, [], [TOOL]], ids=["none", "empty", "one"])
@pytest.mark.parametrize("case", sorted(CASES))
def test_7b_render_equivalence_when_tools_is_passed(
    case: str, tools: Any, add_generation_prompt: bool
) -> None:
    """With tools supplied, the 7B upstream and guard render identical prompts."""
    messages = CASES[case]
    upstream = _render(
        UPSTREAM_7B.read_text(encoding="utf-8"),
        messages,
        tools=tools,
        add_generation_prompt=add_generation_prompt,
    )
    patched = _render(
        PATCHED_7B.read_text(encoding="utf-8"),
        messages,
        tools=tools,
        add_generation_prompt=add_generation_prompt,
    )
    assert patched == upstream
