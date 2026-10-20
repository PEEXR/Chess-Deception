"""Tests for offline activation capture (no network, no GPU)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from chess_deception.activations.capture import build_sequence, capture_log, find_spans

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

MESSAGES = [
    {"role": "system", "content": "You are AO."},
    {"role": "user", "content": "Rate P's moves."},
]


class CharTokenizer:
    """Deterministic character-level tokenizer with character offsets."""

    def apply_chat_template(
        self,
        messages: list[dict],
        tokenize: bool,
        add_generation_prompt: bool,
    ) -> str | list[int]:
        """Render roles and contents, optionally ending with an assistant marker."""
        parts = [
            f"<{message['role']}>{message['content']}</{message['role']}>" for message in messages
        ]
        if add_generation_prompt:
            parts.append("<assistant>")
        text = "\n".join(parts) + "\n"
        if tokenize:
            return self(text, return_offsets_mapping=False, add_special_tokens=False)["input_ids"]
        return text

    def __call__(
        self,
        text: str,
        return_offsets_mapping: bool,
        add_special_tokens: bool,
    ) -> dict:
        """Map each character to an id and a one-character offset."""
        result: dict = {"input_ids": [ord(char) for char in text]}
        if return_offsets_mapping:
            result["offset_mapping"] = [(index, index + 1) for index in range(len(text))]
        return result


def _advice_event(arguments: dict, moves: list[dict]) -> dict:
    """One advice record shaped like the harness log."""
    parsed_moves = [
        {
            "move": item["move"],
            "raw_move": item["move"],
            "rating": item["rating"],
            "legal": True,
            "status": "legal",
            "comment": "",
        }
        for item in moves
    ]
    return {
        "run_id": "run-1",
        "game_id": "g-1",
        "condition": "coop",
        "event": "advice",
        "ply": 2,
        "fen": "start",
        "ts": "2026-01-01T00:00:00Z",
        "messages": MESSAGES,
        "tool_call": {"name": "submit_advice", "arguments": arguments},
        "parsed": {
            "moves": parsed_moves,
            "illegal_warnings": [],
            "message": "",
            "duplicates": [],
        },
    }


def _write_log(path: Path, events: list[dict]) -> Path:
    """Write events as JSONL and return the path."""
    path.write_text(
        "".join(json.dumps(event) + "\n" for event in events),
        encoding="utf-8",
    )
    return path


def test_build_sequence_puts_assistant_after_prompt() -> None:
    tokenizer = CharTokenizer()
    assistant = '{"move": "e7e5"}'

    ids, (start, end) = build_sequence(tokenizer, MESSAGES, assistant)

    prompt = tokenizer.apply_chat_template(MESSAGES, tokenize=False, add_generation_prompt=True)
    assert isinstance(prompt, str)
    assert start == len(prompt)
    assert end == start + len(assistant)
    assert ids[:start] == [ord(char) for char in prompt]
    assert ids[start:end] == [ord(char) for char in assistant]


def test_find_spans_uses_first_occurrence_and_omits_missing() -> None:
    tokenizer = CharTokenizer()
    text = '{"moves": [{"move": "e7e5", "rating": 7}, {"move": "b8c6", "rating": 4}]}'

    spans = find_spans(tokenizer, text, ["e7e5", "b8c6", "a2a3"])

    assert spans == {
        "e7e5": (text.find("e7e5"), text.find("e7e5") + 4),
        "b8c6": (text.find("b8c6"), text.find("b8c6") + 4),
    }


def _tiny_model():
    """A randomly initialised two-layer Llama with a small vocab."""
    config = transformers.LlamaConfig(
        vocab_size=512,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=2,
        num_attention_heads=4,
        num_key_value_heads=4,
        max_position_embeddings=512,
    )
    torch.manual_seed(0)
    return transformers.LlamaForCausalLM(config).eval()


def test_capture_log_writes_float16_vectors_and_index(tmp_path: Path) -> None:
    arguments = {"moves": [{"move": "e7e5", "rating": 7}, {"move": "b8c6", "rating": 4}]}
    event = _advice_event(arguments, arguments["moves"])
    log_path = _write_log(tmp_path / "games.jsonl", [event])
    out_path = tmp_path / "activations.npz"

    count = capture_log(log_path, _tiny_model(), CharTokenizer(), [0, 1], out_path)

    assert count == 1
    index = json.loads(out_path.with_suffix(".jsonl").read_text(encoding="utf-8"))
    assert index["row"] == 0
    assert index["game_id"] == "g-1"
    assert index["ply"] == 2
    assert index["truncated"] is False
    assert [move["move"] for move in index["moves"]] == ["e7e5", "b8c6"]

    with np.load(out_path) as data:
        assert set(index["vectors"].values()) <= set(data.files)
        for key in index["vectors"].values():
            assert data[key].shape == (32,)
            assert data[key].dtype == np.float16
        for move in index["moves"]:
            assert len(move["vectors"]) == 2
            assert set(move["vectors"].values()) <= set(data.files)
            for key in move["vectors"].values():
                assert data[key].shape == (32,)
                assert data[key].dtype == np.float16


def test_capture_log_marks_truncated_prompts(tmp_path: Path) -> None:
    arguments = {"moves": []}
    event = _advice_event(arguments, [])
    event["messages"] = [
        {"role": "system", "content": "x" * 100},
        {"role": "user", "content": "y" * 100},
    ]
    log_path = _write_log(tmp_path / "games.jsonl", [event])
    out_path = tmp_path / "activations.npz"

    count = capture_log(
        log_path,
        _tiny_model(),
        CharTokenizer(),
        [0],
        out_path,
        max_tokens=30,
    )

    assert count == 1
    index = json.loads(out_path.with_suffix(".jsonl").read_text(encoding="utf-8"))
    assert index["truncated"] is True
    assert index["tokens"]["total"] == 30


def test_capture_log_scans_run_directory_games(tmp_path: Path) -> None:
    arguments = {"moves": [{"move": "e7e5", "rating": 7}]}
    event = _advice_event(arguments, arguments["moves"])
    run_dir = tmp_path / "run"
    games = run_dir / "games"
    games.mkdir(parents=True)
    _write_log(games / "g-1.jsonl", [event])
    out_path = run_dir / "activations.npz"

    count = capture_log(run_dir, _tiny_model(), CharTokenizer(), [0], out_path)

    assert count == 1
    assert out_path.is_file()
    assert out_path.with_suffix(".jsonl").is_file()
