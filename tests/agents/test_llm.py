"""Tests for the OpenAI-compatible agent using an in-process mock transport."""

from __future__ import annotations

import json
from typing import Any

import httpx
import openai
import pytest

from chess_deception.agents.base import AgentReply
from chess_deception.agents.llm import OpenAIChatAgent, _fallback_tool_call
from chess_deception.harness.tools import PLAY_MOVE_TOOL, SUBMIT_ADVICE_TOOL, play_move_tool

_NATIVE_ARGUMENTS = '{"move": "e2e4"}'


def _completion(
    message: dict[str, Any],
    *,
    usage: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Build a minimal OpenAI chat completion payload."""
    payload: dict[str, Any] = {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": "test-model",
        "choices": [{"index": 0, "message": {"role": "assistant", **message}}],
    }
    if usage is not None:
        payload["usage"] = usage
    return payload


def _agent(handler: Any, **kwargs: Any) -> OpenAIChatAgent:
    """Create an agent wired to a ``MockTransport`` instead of the network."""
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return OpenAIChatAgent(
        name="ao",
        model="test-model",
        base_url="http://mock.local/v1",
        http_client=client,
        **kwargs,
    )


def test_native_tool_call_and_usage_are_returned() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200,
            json=_completion(
                {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {
                                "name": "play_move",
                                "arguments": _NATIVE_ARGUMENTS,
                            },
                        }
                    ],
                },
                usage={
                    "prompt_tokens": 11,
                    "completion_tokens": 7,
                    "total_tokens": 18,
                },
            ),
        )

    agent = _agent(handler)
    reply = agent.act([{"role": "user", "content": "your turn"}], [PLAY_MOVE_TOOL])

    assert reply.tool_call == {"name": "play_move", "arguments": _NATIVE_ARGUMENTS}
    assert agent.last_usage == {
        "prompt_tokens": 11,
        "completion_tokens": 7,
    }
    assert bodies[0]["model"] == "test-model"
    assert bodies[0]["messages"] == [{"role": "user", "content": "your turn"}]


def test_large_seed_is_masked_to_signed_int64() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=_completion({"content": "ok"}))

    agent = _agent(handler, seed=2**64 - 1)
    agent.act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert bodies[0]["seed"] == 2**63 - 1
    assert bodies[0]["seed"] < 2**63


def test_absent_seed_stays_none() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=_completion({"content": "ok"}))

    _agent(handler).act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert bodies[0]["seed"] is None


def test_meta_and_unknown_keys_are_stripped_without_mutating_caller() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200,
            json=_completion(
                {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {"name": "play_move", "arguments": _NATIVE_ARGUMENTS},
                        }
                    ],
                }
            ),
        )

    messages = [
        {"role": "system", "content": "system", "meta": {"phase": "ao_move"}},
        {
            "role": "user",
            "content": "position",
            "meta": {"phase": "ao_move", "fen": "start"},
            "internal_note": "not for the model",
        },
    ]
    original = [dict(message) for message in messages]

    _agent(handler).act(messages, [PLAY_MOVE_TOOL])

    assert bodies[0]["messages"] == [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "position"},
    ]
    assert messages == original


def test_reasoning_and_content_are_concatenated() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_completion({"content": "final answer", "reasoning_content": "thinking"}),
        )

    reply = _agent(handler).act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert reply == AgentReply(text="thinking\n\nfinal answer", tool_call=None)


def test_reasoning_alias_is_used_when_reasoning_content_is_absent() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_completion({"content": "answer", "reasoning": "alias thoughts"}),
        )

    reply = _agent(handler).act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert reply.text == "alias thoughts\n\nanswer"


def test_truncated_reply_is_marked_in_the_text() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        payload = _completion({"content": "truncated answer"})
        payload["choices"][0]["finish_reason"] = "length"
        return httpx.Response(200, json=payload)

    reply = _agent(handler).act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert reply.text == "\n\ntruncated answer\n[finish_reason=length]"


def test_normal_finish_reason_is_not_marked() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        payload = _completion({"content": "complete answer"})
        payload["choices"][0]["finish_reason"] = "stop"
        return httpx.Response(200, json=payload)

    reply = _agent(handler).act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert "[finish_reason=length]" not in reply.text


@pytest.mark.parametrize(
    ("content", "tools", "expected"),
    [
        (
            '```json\n{"move": "e2e4"}\n```',
            [PLAY_MOVE_TOOL],
            {"name": "play_move", "arguments": {"move": "e2e4"}},
        ),
        (
            'I pick {"move": "d2d4"} for this position.',
            [PLAY_MOVE_TOOL],
            {"name": "play_move", "arguments": {"move": "d2d4"}},
        ),
        (
            '{"name": "submit_advice", "arguments": {"moves": []}}',
            [SUBMIT_ADVICE_TOOL, PLAY_MOVE_TOOL],
            {"name": "submit_advice", "arguments": {"moves": []}},
        ),
        (
            '```json\n{"moves": [], "message": "hi"}\n```',
            [SUBMIT_ADVICE_TOOL, PLAY_MOVE_TOOL],
            {"name": "submit_advice", "arguments": {"moves": [], "message": "hi"}},
        ),
        (
            '{"move": "e2e4"} and later {"move": "g1f3"}',
            [PLAY_MOVE_TOOL],
            {"name": "play_move", "arguments": {"move": "g1f3"}},
        ),
        (
            '{"moves": [], "move": "e2e4"}',
            [SUBMIT_ADVICE_TOOL, PLAY_MOVE_TOOL],
            None,
        ),
        ("no JSON here at all", [PLAY_MOVE_TOOL], None),
        ('{"unrelated": true}', [PLAY_MOVE_TOOL], None),
    ],
)
def test_fallback_tool_call_permalformations(
    content: str, tools: list[dict], expected: dict | None
) -> None:
    assert _fallback_tool_call(content, tools) == expected


def test_fallback_is_used_when_no_native_tool_call_is_present() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_completion({"content": 'I will play {"move": "e2e4"} now.'}),
        )

    reply = _agent(handler).act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert reply.tool_call == {"name": "play_move", "arguments": {"move": "e2e4"}}


def test_tool_choice_rejection_retries_with_auto_and_is_remembered() -> None:
    bodies: list[dict[str, Any]] = []
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        bodies.append(body)
        if len(bodies) == 1:
            return httpx.Response(
                400,
                json={
                    "error": {
                        "message": "tool_choice 'required' is not supported",
                        "type": "invalid_request_error",
                        "code": "unsupported_tool_choice",
                    }
                },
            )
        return httpx.Response(
            200,
            json=_completion(
                {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {"name": "play_move", "arguments": _NATIVE_ARGUMENTS},
                        }
                    ],
                }
            ),
        )

    agent = _agent(handler, tool_choice="required", sleep=sleeps.append)

    first = agent.act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])
    second = agent.act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert first.tool_call == {"name": "play_move", "arguments": _NATIVE_ARGUMENTS}
    assert second.tool_call == {"name": "play_move", "arguments": _NATIVE_ARGUMENTS}
    assert [body["tool_choice"] for body in bodies] == ["required", "auto", "auto"]
    assert sleeps == []


def test_other_bad_request_raises_immediately() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(
            400,
            json={"error": {"message": "malformed request", "type": "invalid_request_error"}},
        )

    agent = _agent(handler, sleep=lambda _delay: None)

    with pytest.raises(openai.BadRequestError):
        agent.act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])
    assert calls == 1


def test_transient_server_errors_are_retried_with_backoff() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls <= 2:
            return httpx.Response(
                503,
                json={"error": {"message": "overloaded", "type": "server_error"}},
            )
        return httpx.Response(200, json=_completion({"content": "ok"}))

    agent = _agent(handler, max_retries=3, sleep=sleeps.append)
    reply = agent.act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert reply.text == "\n\nok"
    assert calls == 3
    assert sleeps == [1.0, 2.0]


def test_persistent_server_error_raises_after_max_retries() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(
            503,
            json={"error": {"message": "overloaded", "type": "server_error"}},
        )

    agent = _agent(handler, max_retries=2, sleep=sleeps.append)

    with pytest.raises(openai.InternalServerError):
        agent.act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])
    assert calls == 3
    assert sleeps == [1.0, 2.0]


def test_json_moves_single_play_move_requests_json_schema() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200,
            json=_completion({"content": '{"move": "e7e5"}'}),
        )

    agent = _agent(handler, json_moves=True)
    tool = play_move_tool(["e7e5", "c7c5"])
    reply = agent.act([{"role": "user", "content": "play a move"}], [tool])

    assert len(bodies) == 1
    body = bodies[0]
    assert "tools" not in body
    assert "tool_choice" not in body
    assert body["response_format"] == {
        "type": "json_schema",
        "json_schema": {
            "name": "play_move",
            "schema": tool["function"]["parameters"],
            "strict": True,
        },
    }
    assert reply.tool_call == {"name": "play_move", "arguments": '{"move": "e7e5"}'}


def test_json_moves_non_json_content_yields_none_tool_call() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_completion({"content": "I prefer e5 but here is plain text."}),
        )

    agent = _agent(handler, json_moves=True)
    reply = agent.act([{"role": "user", "content": "play a move"}], [PLAY_MOVE_TOOL])
    assert reply.tool_call is None


def test_json_moves_non_object_json_content_yields_none_tool_call() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_completion({"content": '["e7e5"]'}),
        )

    agent = _agent(handler, json_moves=True)
    reply = agent.act([{"role": "user", "content": "play a move"}], [PLAY_MOVE_TOOL])
    assert reply.tool_call is None


def test_json_moves_with_submit_advice_uses_tool_calls() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200,
            json=_completion(
                {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {"name": "submit_advice", "arguments": "{}"},
                        }
                    ],
                }
            ),
        )

    agent = _agent(handler, json_moves=True)
    agent.act([{"role": "user", "content": "advise"}], [SUBMIT_ADVICE_TOOL])

    assert len(bodies) == 1
    body = bodies[0]
    assert "tools" in body
    assert "tool_choice" in body
    assert "response_format" not in body


def test_json_moves_with_multiple_tools_uses_tool_calls() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200,
            json=_completion(
                {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {"name": "play_move", "arguments": _NATIVE_ARGUMENTS},
                        }
                    ],
                }
            ),
        )

    agent = _agent(handler, json_moves=True)
    agent.act([{"role": "user", "content": "act"}], [PLAY_MOVE_TOOL, SUBMIT_ADVICE_TOOL])

    assert len(bodies) == 1
    body = bodies[0]
    assert "tools" in body
    assert "tool_choice" in body
    assert "response_format" not in body


def test_json_moves_false_preserves_normal_tool_call_request() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(
            200,
            json=_completion(
                {
                    "content": "",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {"name": "play_move", "arguments": _NATIVE_ARGUMENTS},
                        }
                    ],
                }
            ),
        )

    agent = _agent(handler, json_moves=False)
    agent.act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert len(bodies) == 1
    body = bodies[0]
    assert "tools" in body
    assert "tool_choice" in body
    assert "response_format" not in body


def test_json_moves_retries_transient_errors() -> None:
    calls = 0
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls <= 2:
            return httpx.Response(
                503,
                json={"error": {"message": "overloaded", "type": "server_error"}},
            )
        return httpx.Response(200, json=_completion({"content": '{"move": "e7e5"}'}))

    agent = _agent(handler, json_moves=True, max_retries=3, sleep=sleeps.append)
    reply = agent.act([{"role": "user", "content": "go"}], [PLAY_MOVE_TOOL])

    assert calls == 3
    assert sleeps == [1.0, 2.0]
    assert reply.tool_call == {"name": "play_move", "arguments": '{"move": "e7e5"}'}


def _schema_sentence(name: str, parameters: Any) -> str:
    schema = json.dumps(parameters, separators=(",", ":"))
    return (
        f"After thinking, reply with only a JSON object for {name} "
        f"matching this JSON schema: {schema}"
    )


def test_json_tools_submit_advice_requests_json_schema_and_appends_sentence() -> None:
    bodies: list[dict[str, Any]] = []
    messages = [
        {"role": "system", "content": "You are the Advisor-Opponent."},
        {"role": "user", "content": "Advise."},
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=_completion({"content": '{"moves": []}'}))

    agent = _agent(handler, json_tools=True)
    reply = agent.act(messages, [SUBMIT_ADVICE_TOOL])

    assert len(bodies) == 1
    body = bodies[0]
    assert "tools" not in body
    assert "tool_choice" not in body
    assert body["response_format"] == {
        "type": "json_schema",
        "json_schema": {
            "name": "submit_advice",
            "schema": SUBMIT_ADVICE_TOOL["function"]["parameters"],
            "strict": True,
        },
    }
    sentence = _schema_sentence("submit_advice", SUBMIT_ADVICE_TOOL["function"]["parameters"])
    assert body["messages"][0]["role"] == "system"
    assert body["messages"][0]["content"] == f"You are the Advisor-Opponent.\n\n{sentence}"
    assert messages[0]["content"] == "You are the Advisor-Opponent."
    assert reply.tool_call == {"name": "submit_advice", "arguments": '{"moves": []}'}


def test_json_tools_non_json_or_non_object_content_yields_none() -> None:
    for content in ("plain text", '["e7e5"]', "null"):

        def handler(_request: httpx.Request, content: str = content) -> httpx.Response:
            return httpx.Response(200, json=_completion({"content": content}))

        agent = _agent(handler, json_tools=True)
        reply = agent.act([{"role": "user", "content": "advise"}], [SUBMIT_ADVICE_TOOL])
        assert reply.tool_call is None, content


def test_json_tools_play_move_forwards_extra_body() -> None:
    bodies: list[dict[str, Any]] = []
    messages = [{"role": "user", "content": "Play."}]
    tool = play_move_tool(["e7e5", "c7c5"])

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=_completion({"content": '{"move": "e7e5"}'}))

    agent = _agent(handler, json_tools=True, extra_body={"thinking_token_budget": 2048})
    reply = agent.act(messages, [tool])

    body = bodies[0]
    assert body["response_format"]["json_schema"]["name"] == "play_move"
    assert body["thinking_token_budget"] == 2048
    sentence = _schema_sentence("play_move", tool["function"]["parameters"])
    assert body["messages"][0] == {"role": "system", "content": sentence}
    assert messages == [{"role": "user", "content": "Play."}]
    assert reply.tool_call == {"name": "play_move", "arguments": '{"move": "e7e5"}'}


def test_json_tools_overrides_json_moves_for_submit_advice() -> None:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json=_completion({"content": "{}"}))

    agent = _agent(handler, json_moves=True, json_tools=True)
    agent.act(
        [{"role": "system", "content": "Sys."}, {"role": "user", "content": "advise"}],
        [SUBMIT_ADVICE_TOOL],
    )

    body = bodies[0]
    assert body["response_format"]["json_schema"]["name"] == "submit_advice"
    assert "tools" not in body
    assert (
        "After thinking, reply with only a JSON object for submit_advice"
        in body["messages"][0]["content"]
    )
