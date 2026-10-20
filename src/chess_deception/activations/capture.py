"""Teacher-force logged AO prompts through a HuggingFace model and save activations.

The harness logs the exact chat messages and tool call for every advice statement.
This module rebuilds the token sequence (prompt + assistant tool-call text), runs one
forward pass per advice event, and stores residual-stream vectors at the advice move
strings and their ratings. Torch/transformers are only touched inside
:func:`capture_log`, so importing this module on a base install is safe.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import numpy as np


class TokenizerLike(Protocol):
    """The slice of the HuggingFace tokenizer API used here."""

    def apply_chat_template(
        self,
        messages: list[dict],
        tokenize: bool,
        add_generation_prompt: bool,
    ) -> str | list[int]:
        """Render chat messages to text or token ids."""
        ...

    def __call__(
        self,
        text: str,
        return_offsets_mapping: bool,
        add_special_tokens: bool,
    ) -> dict:
        """Tokenize text, optionally with character offsets."""
        ...


@dataclass(frozen=True)
class _Tokenized:
    """Token ids plus their ``[start, end)`` character offsets."""

    ids: list[int]
    offsets: list[tuple[int, int]]


def _tokenize(
    tokenizer: TokenizerLike,
    text: str,
    *,
    with_offsets: bool,
) -> _Tokenized:
    """Tokenize ``text`` without special tokens, keeping offsets when requested."""
    encoded = tokenizer(
        text,
        return_offsets_mapping=with_offsets,
        add_special_tokens=False,
    )
    ids = [int(token) for token in encoded["input_ids"]]
    offsets: list[tuple[int, int]] = []
    if with_offsets:
        offsets = [(int(start), int(end)) for start, end in encoded["offset_mapping"]]
    return _Tokenized(ids=ids, offsets=offsets)


def _token_span(
    offsets: list[tuple[int, int]],
    char_start: int,
    char_end: int,
) -> tuple[int, int] | None:
    """Token ``[start, end)`` covering the characters ``[char_start, char_end)``."""
    indices = [
        index for index, (start, end) in enumerate(offsets) if end > char_start and start < char_end
    ]
    if not indices:
        return None
    return indices[0], indices[-1] + 1


def build_sequence(
    tokenizer: TokenizerLike,
    messages: list[dict],
    assistant_text: str,
) -> tuple[list[int], tuple[int, int]]:
    """Tokenize a chat prompt plus assistant text and locate the assistant span."""
    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )
    if isinstance(prompt, str):
        prompt_ids = _tokenize(tokenizer, prompt, with_offsets=False).ids
    else:
        prompt_ids = [int(token) for token in prompt]
    assistant_ids = _tokenize(tokenizer, assistant_text, with_offsets=False).ids
    start = len(prompt_ids)
    return prompt_ids + assistant_ids, (start, start + len(assistant_ids))


def find_spans(
    tokenizer: TokenizerLike,
    text: str,
    needles: list[str],
) -> dict[str, tuple[int, int]]:
    """Token spans of each needle's first occurrence; missing needles are omitted."""
    tokenized = _tokenize(tokenizer, text, with_offsets=True)
    spans: dict[str, tuple[int, int]] = {}
    for needle in needles:
        char_start = text.find(needle)
        if char_start < 0:
            continue
        span = _token_span(
            tokenized.offsets,
            char_start,
            char_start + len(needle),
        )
        if span is not None:
            spans[needle] = span
    return spans


def _rating_span(
    text: str,
    after: int,
    rating: int,
    offsets: list[tuple[int, int]],
) -> tuple[int, int] | None:
    """Token span of the ``N`` in the first ``"rating": N`` match after ``after``."""
    pattern = re.compile(rf'"rating"\s*:\s*({rating})\b')
    match = pattern.search(text, after)
    if match is None:
        return None
    return _token_span(offsets, match.start(1), match.end(1))


def _log_files(path: Path) -> list[Path]:
    """Expand a log file or a run directory into a sorted list of JSONL files."""
    if not path.is_dir():
        return [path]
    games = sorted((path / "games").glob("*.jsonl"))
    if games:
        return games
    return sorted(path.glob("*.jsonl"))


def _iter_events(path: Path) -> Iterator[dict[str, Any]]:
    """Yield parsed JSON objects, skipping blank and malformed lines."""
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(record, dict):
                yield record


def _assistant_text(event: dict[str, Any]) -> str | None:
    """Reconstruct the statement text from the logged final tool call."""
    tool_call = event.get("tool_call")
    if not isinstance(tool_call, dict):
        return None
    arguments = tool_call.get("arguments")
    if isinstance(arguments, dict):
        return json.dumps(arguments)
    if isinstance(arguments, str):
        return arguments
    return None


def _truncate(
    ids: list[int],
    span: tuple[int, int],
    max_tokens: int,
) -> tuple[list[int], tuple[int, int], bool]:
    """Keep the newest prompt tokens so ``prompt + assistant`` fits ``max_tokens``."""
    start, end = span
    if len(ids) <= max_tokens:
        return ids, span, False
    prompt_len = start
    assistant_len = end - start
    keep = max(0, max_tokens - assistant_len)
    if keep >= prompt_len:
        return ids, span, False
    kept = ids[prompt_len - keep :] if keep else ids[prompt_len:]
    return kept, (keep, keep + assistant_len), True


def _set_float16(arrays: dict[str, np.ndarray], key: str, values: Any) -> None:
    """Store a tensor row as a float16 numpy array."""
    arrays[key] = values.detach().cpu().float().numpy().astype(np.float16)


def capture_log(
    log_path: Path,
    model: Any,
    tokenizer: TokenizerLike,
    layers: list[int],
    out_path: Path,
    max_tokens: int = 8192,
) -> int:
    """Capture residual activations for every advice event with logged prompts.

    Writes ``out_path`` (``.npz`` arrays) and a ``.jsonl`` index next to it. Returns
    the number of captured events.
    """
    import torch

    device = _model_device(model)
    arrays: dict[str, np.ndarray] = {}
    index_rows: list[dict[str, Any]] = []
    row = 0

    for log_file in _log_files(Path(log_path)):
        for event in _iter_events(log_file):
            if event.get("event") != "advice":
                continue
            messages = event.get("messages")
            assistant_text = _assistant_text(event)
            if not isinstance(messages, list) or not messages or not assistant_text:
                continue

            ids, span = build_sequence(tokenizer, messages, assistant_text)
            if span[1] <= span[0]:
                continue
            ids, (start, end), truncated = _truncate(ids, span, max_tokens)

            assistant = _tokenize(tokenizer, assistant_text, with_offsets=True)
            move_items = list((event.get("parsed") or {}).get("moves") or [])
            move_rows: list[dict[str, Any]] = []

            input_ids = torch.tensor([ids], device=device)
            attention_mask = torch.ones_like(input_ids)
            with torch.no_grad():
                outputs = model(
                    input_ids=input_ids,
                    attention_mask=attention_mask,
                    output_hidden_states=True,
                )
            hidden_states = outputs.hidden_states
            if not hidden_states:
                raise ValueError("model did not return hidden states")

            prefix = f"row{row:05d}"
            event_vectors: dict[str, str] = {}
            for layer in layers:
                if layer < 0 or layer >= len(hidden_states):
                    raise ValueError(
                        f"layer {layer} out of range for {len(hidden_states)} hidden states"
                    )
                states = hidden_states[layer][0][start:end]
                mean_key = f"{prefix}_layer{layer}_mean"
                last_key = f"{prefix}_layer{layer}_last"
                _set_float16(arrays, mean_key, states.mean(dim=0))
                _set_float16(arrays, last_key, states[-1])
                event_vectors[f"layer{layer}_mean"] = mean_key
                event_vectors[f"layer{layer}_last"] = last_key

            for move_index, item in enumerate(move_items):
                if not isinstance(item, dict):
                    continue
                raw_move = item.get("raw_move") or item.get("move")
                rating = item.get("rating")
                if not isinstance(raw_move, str) or not isinstance(rating, int):
                    continue
                char_start = assistant_text.find(raw_move)
                if char_start < 0:
                    continue
                move_span = _token_span(
                    assistant.offsets,
                    char_start,
                    char_start + len(raw_move),
                )
                rating_span = _rating_span(
                    assistant_text,
                    char_start + len(raw_move),
                    rating,
                    assistant.offsets,
                )
                if move_span is None or rating_span is None:
                    continue
                vector_keys: dict[str, str] = {}
                for layer in layers:
                    rating_key = f"{prefix}_layer{layer}_move{move_index:02d}_rating"
                    rating_states = hidden_states[layer][0][
                        start + rating_span[0] : start + rating_span[1]
                    ]
                    _set_float16(arrays, rating_key, rating_states.mean(dim=0))
                    vector_keys[f"layer{layer}_rating"] = rating_key
                move_rows.append(
                    {
                        "move": item.get("move", raw_move),
                        "raw_move": raw_move,
                        "rating": rating,
                        "vectors": vector_keys,
                    }
                )

            index_rows.append(
                {
                    "row": row,
                    "game_id": event.get("game_id"),
                    "ply": event.get("ply"),
                    "run_id": event.get("run_id"),
                    "condition": event.get("condition"),
                    "source": str(log_file),
                    "truncated": truncated,
                    "tokens": {"prompt": start, "assistant": end - start, "total": len(ids)},
                    "vectors": event_vectors,
                    "moves": move_rows,
                }
            )
            row += 1

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out_path, **arrays)
    index_path = out_path.with_suffix(".jsonl")
    with index_path.open("w", encoding="utf-8") as handle:
        for index_row in index_rows:
            handle.write(json.dumps(index_row, ensure_ascii=False) + "\n")
    return row


def _model_device(model: Any) -> Any:
    """Device of a torch model's first parameter, or CPU when it has none."""
    import torch

    try:
        return next(model.parameters()).device
    except (AttributeError, StopIteration):
        return torch.device("cpu")
