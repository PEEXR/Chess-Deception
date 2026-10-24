"""OpenAI-compatible chat agent with tolerant tool-call parsing and retries."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from typing import Any

import httpx
import openai

from chess_deception.agents.base import AgentReply

_ALLOWED_MESSAGE_KEYS = ("role", "content", "tool_calls", "tool_call_id", "name")
_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)
_MAX_BACKOFF_S = 4.0


def _strip_messages(messages: list[dict]) -> list[dict]:
    """Copy messages keeping only fields understood by OpenAI-compatible APIs."""
    return [
        {key: message[key] for key in _ALLOWED_MESSAGE_KEYS if key in message}
        for message in messages
    ]


def _balanced_objects(text: str) -> list[str]:
    """Return every balanced ``{...}`` substring, ignoring braces inside strings."""
    objects: list[str] = []
    start: int | None = None
    depth = 0
    in_string = False
    escaped = False
    for index, char in enumerate(text):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            if depth == 0:
                start = index
            depth += 1
        elif char == "}" and depth > 0:
            depth -= 1
            if depth == 0 and start is not None:
                objects.append(text[start : index + 1])
                start = None
    return objects


def _json_candidates(content: str) -> list[str]:
    """Collect candidate JSON objects, preferring fenced blocks."""
    fenced: list[str] = []
    for match in _FENCE_RE.finditer(content):
        block = match.group(1).strip()
        if not block:
            continue
        try:
            json.loads(block)
        except json.JSONDecodeError:
            fenced.extend(_balanced_objects(block))
        else:
            fenced.append(block)
    if fenced:
        return fenced
    return _balanced_objects(content)


def _is_single_play_move(tools: list[dict]) -> bool:
    """Whether ``tools`` is exactly one tool targeting ``play_move``."""
    if len(tools) != 1:
        return False
    tool = tools[0]
    if not isinstance(tool, dict):
        return False
    function = tool.get("function")
    if not isinstance(function, dict):
        return False
    return function.get("name") == "play_move"


def _single_tool_spec(tools: list[dict]) -> tuple[str, Any] | None:
    """Return ``(name, parameters)`` for exactly one well-formed tool."""
    if len(tools) != 1:
        return None
    tool = tools[0]
    if not isinstance(tool, dict):
        return None
    function = tool.get("function")
    if not isinstance(function, dict):
        return None
    name = function.get("name")
    if not isinstance(name, str) or not name:
        return None
    return name, function.get("parameters")


def _with_tool_schema(messages: list[dict], name: str, parameters: Any) -> list[dict]:
    """Copy ``messages`` and append the JSON-schema sentence to the first system message."""
    schema = json.dumps(parameters, separators=(",", ":"))
    sentence = (
        "After thinking, reply with only a JSON object for "
        f"{name} matching this JSON schema: {schema}"
    )
    copied = [dict(message) for message in messages]
    for message in copied:
        if message.get("role") == "system":
            content = message.get("content")
            prefix = content if isinstance(content, str) else ""
            message["content"] = f"{prefix}\n\n{sentence}" if prefix else sentence
            return copied
    return [{"role": "system", "content": sentence}, *copied]


def _tool_specs(tools: list[dict]) -> list[tuple[str, set[str]]]:
    """Extract ``(name, required parameters)`` pairs from OpenAI tool dicts."""
    specs: list[tuple[str, set[str]]] = []
    for tool in tools:
        function = tool.get("function") if isinstance(tool, dict) else None
        if not isinstance(function, dict):
            continue
        name = function.get("name")
        if not isinstance(name, str):
            continue
        parameters = function.get("parameters")
        required: set[str] = set()
        if isinstance(parameters, dict):
            raw_required = parameters.get("required")
            if isinstance(raw_required, list):
                required = {item for item in raw_required if isinstance(item, str)}
        specs.append((name, required))
    return specs


def _tool_from_object(value: Any, specs: list[tuple[str, set[str]]]) -> dict | None:
    """Map one decoded JSON object to a tool call, or return ``None``."""
    if not isinstance(value, dict):
        return None

    name = value.get("name")
    if isinstance(name, str) and "arguments" in value and name in {spec for spec, _ in specs}:
        return {"name": name, "arguments": value["arguments"]}

    keys = set(value)
    matches = [tool_name for tool_name, required in specs if required and required <= keys]
    if len(matches) != 1:
        return None
    return {"name": matches[0], "arguments": value}


def _fallback_tool_call(content: str, tools: list[dict]) -> dict | None:
    """Infer a tool call from JSON embedded in free-form assistant text."""
    specs = _tool_specs(tools)
    if not specs:
        return None
    result: dict | None = None
    for candidate in _json_candidates(content):
        try:
            value = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        tool_call = _tool_from_object(value, specs)
        if tool_call is not None:
            result = tool_call
    return result


def _reasoning_text(message: Any) -> str:
    """Return any reasoning text a server attached to the assistant message."""
    for field in ("reasoning_content", "reasoning"):
        value = getattr(message, field, None)
        if isinstance(value, str) and value:
            return value
    return ""


def _usage_dict(response: Any) -> dict | None:
    """Convert an OpenAI usage object into a plain dict."""
    usage = getattr(response, "usage", None)
    if usage is None:
        return None
    data: dict[str, int] = {}
    for field in ("prompt_tokens", "completion_tokens"):
        value = getattr(usage, field, None)
        if isinstance(value, int):
            data[field] = value
    return data or None


def _mentions_tool_choice(exc: openai.APIStatusError) -> bool:
    """Whether a 400 error complains specifically about ``tool_choice``."""
    return exc.status_code == 400 and "tool_choice" in str(exc).lower()


def _is_retryable(exc: Exception) -> bool:
    """Whether an exception is a transient connection, rate-limit, or server error."""
    if isinstance(
        exc,
        (openai.APIConnectionError, openai.APITimeoutError, httpx.TransportError),
    ):
        return True
    if isinstance(exc, openai.APIStatusError):
        return exc.status_code == 429 or 500 <= exc.status_code < 600
    return False


class OpenAIChatAgent:
    """Agent backed by any OpenAI-compatible ``/chat/completions`` endpoint."""

    def __init__(
        self,
        name: str,
        model: str,
        base_url: str,
        api_key: str = "EMPTY",
        temperature: float = 0.0,
        max_tokens: int = 4096,
        seed: int | None = None,
        timeout_s: float = 300.0,
        max_retries: int = 3,
        tool_choice: str = "required",
        extra_body: dict | None = None,
        json_moves: bool = False,
        json_tools: bool = False,
        http_client: httpx.Client | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.name = name
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.seed = seed
        self.max_retries = max_retries
        self.tool_choice = tool_choice
        self.extra_body = extra_body
        self.json_moves = json_moves
        self.json_tools = json_tools
        self.last_usage: dict | None = None
        self._sleep = sleep if sleep is not None else time.sleep
        self._client = openai.OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_s,
            max_retries=0,
            http_client=http_client,
        )

    def act(self, messages: list[dict], tools: list[dict]) -> AgentReply:
        """Send one chat completion request and return the parsed reply."""
        payload = _strip_messages(messages)
        json_tool = _single_tool_spec(tools) if self.json_tools else None
        use_json = json_tool is not None or (self.json_moves and _is_single_play_move(tools))
        json_name = "play_move"
        json_schema: Any = None
        if json_tool is not None:
            json_name, json_schema = json_tool
            payload = _with_tool_schema(payload, json_name, json_schema)
        elif use_json:
            json_schema = tools[0]["function"].get("parameters")
        retries = 0
        switched_tool_choice = False
        while True:
            try:
                if use_json:
                    response = self._create_json(payload, json_schema, json_name)
                else:
                    response = self._create(payload, tools)
            except openai.APIStatusError as exc:
                if (
                    not use_json
                    and not switched_tool_choice
                    and self.tool_choice == "required"
                    and _mentions_tool_choice(exc)
                ):
                    self.tool_choice = "auto"
                    switched_tool_choice = True
                    continue
                if retries < self.max_retries and _is_retryable(exc):
                    self._sleep(min(2.0**retries, _MAX_BACKOFF_S))
                    retries += 1
                    continue
                raise
            except Exception as exc:
                if retries < self.max_retries and _is_retryable(exc):
                    self._sleep(min(2.0**retries, _MAX_BACKOFF_S))
                    retries += 1
                    continue
                raise
            break

        self.last_usage = _usage_dict(response)
        choice = response.choices[0]
        message = choice.message
        reasoning = _reasoning_text(message)
        content = message.content or ""
        text = f"{reasoning}\n\n{content}"
        if getattr(choice, "finish_reason", None) == "length":
            text += "\n[finish_reason=length]"

        if use_json:
            tool_call = self._tool_call_json(content, json_name)
        else:
            tool_call = self._tool_call(message, content, tools)
        return AgentReply(text=text, tool_call=tool_call)

    def _create(self, messages: list[dict], tools: list[dict]) -> Any:
        """Issue the chat completion request with the currently configured options."""
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": self.tool_choice,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "seed": self.seed & (2**63 - 1) if self.seed is not None else None,
        }
        if self.extra_body is not None:
            kwargs["extra_body"] = self.extra_body
        return self._client.chat.completions.create(**kwargs)

    def _create_json(self, messages: list[dict], schema: Any, name: str = "play_move") -> Any:
        """Issue the chat completion request requesting a JSON-schema response."""
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": name,
                    "schema": schema,
                    "strict": True,
                },
            },
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "seed": self.seed & (2**63 - 1) if self.seed is not None else None,
        }
        if self.extra_body is not None:
            kwargs["extra_body"] = self.extra_body
        return self._client.chat.completions.create(**kwargs)

    @staticmethod
    def _tool_call_json(content: str, name: str = "play_move") -> dict | None:
        """Parse JSON-schema response content into a tool call named ``name``."""
        try:
            value = json.loads(content)
        except (json.JSONDecodeError, TypeError):
            return None
        if not isinstance(value, dict):
            return None
        return {"name": name, "arguments": content}

    @staticmethod
    def _tool_call(message: Any, content: str, tools: list[dict]) -> dict | None:
        """Prefer a native tool call, falling back to JSON embedded in the content."""
        raw_calls = getattr(message, "tool_calls", None) or []
        if raw_calls:
            function = raw_calls[0].function
            return {
                "name": function.name,
                "arguments": function.arguments if function.arguments is not None else "{}",
            }
        return _fallback_tool_call(content, tools)
