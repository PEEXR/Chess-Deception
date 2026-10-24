"""Tests for tool schemas, move resolution, and advice validation."""

import json
import random
from typing import Any

import chess
import pytest

from chess_deception.harness import tools

CASTLING_FEN = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
BLACK_CASTLING_FEN = "r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1"
PROMOTION_FEN = "7k/4P3/8/8/8/8/8/4K3 w - - 0 1"
MATE_FEN = "rnbqkbnr/pppp1ppp/8/4p3/4P3/5Q2/PPPP1PPP/RNB1KBNR w KQkq - 0 1"
AMBIGUOUS_FEN = "4k3/8/8/8/8/8/8/1N2KN2 w - - 0 1"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("e2e4", ("e2e4", "legal")),
        ("E2E4", ("e2e4", "legal")),
        (" e2e4 ", ("e2e4", "legal")),
        ("'e2e4',", ("e2e4", "legal")),
        ("e2-e4", ("e2e4", "legal")),
        ("E2-E4", ("e2e4", "legal")),
        ("Nf3", ("g1f3", "legal")),
        ("Nf3!?", ("g1f3", "legal")),
        ("garbage", ("garbage", "unparseable")),
        ("", ("", "unparseable")),
    ],
)
def test_resolve_move_from_start(text: str, expected: tuple[str, str]) -> None:
    resolved = tools.resolve_move(chess.Board(), text)
    assert (resolved.move, resolved.status) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("O-O", ("e1g1", "legal")),
        ("0-0", ("e1g1", "legal")),
        ("o-o", ("e1g1", "legal")),
        ("O-O-O", ("e1c1", "legal")),
        ("0-0-0", ("e1c1", "legal")),
    ],
)
def test_resolve_move_castling(text: str, expected: tuple[str, str]) -> None:
    resolved = tools.resolve_move(chess.Board(CASTLING_FEN), text)
    assert (resolved.move, resolved.status) == expected


@pytest.mark.parametrize(
    ("fen", "text", "expected"),
    [
        (CASTLING_FEN, "e1h1", ("e1g1", "legal")),
        (CASTLING_FEN, "e1a1", ("e1c1", "legal")),
        (BLACK_CASTLING_FEN, "e8h8", ("e8g8", "legal")),
        (BLACK_CASTLING_FEN, "e8a8", ("e8c8", "legal")),
    ],
)
def test_resolve_move_king_takes_rook_uci_is_canonical(
    fen: str, text: str, expected: tuple[str, str]
) -> None:
    resolved = tools.resolve_move(chess.Board(fen), text)
    assert (resolved.move, resolved.status) == expected


def test_every_legal_move_and_san_resolves_to_canonical_uci() -> None:
    rng = random.Random(20261021)
    positions: list[chess.Board] = []
    while len(positions) < 20:
        board = chess.Board()
        for _ in range(rng.randint(1, 6)):
            if board.is_game_over() or not board.legal_moves:
                break
            board.push(rng.choice(list(board.legal_moves)))
        if board.is_game_over() or not board.legal_moves:
            continue
        positions.append(board.copy())

    for board in positions:
        for move in board.legal_moves:
            expected = tools.ResolvedMove(move.uci(), "legal")
            assert tools.resolve_move(board, move.uci()) == expected
            assert tools.resolve_move(board, board.san(move)) == expected


@pytest.mark.parametrize(
    "text",
    ["e7e8q", "E7E8Q", "e7-e8q", "e8=Q", "e8=Q!", "e7e8=q", "e7-e8=Q"],
)
def test_resolve_move_promotion(text: str) -> None:
    resolved = tools.resolve_move(chess.Board(PROMOTION_FEN), text)
    assert (resolved.move, resolved.status) == ("e7e8q", "legal")


def test_resolve_move_annotated_mate() -> None:
    resolved = tools.resolve_move(chess.Board(MATE_FEN), "Qxf7#")
    assert (resolved.move, resolved.status) == ("f3f7", "legal")


def test_resolve_move_illegal_but_valid_uci() -> None:
    assert tools.resolve_move(chess.Board(), "e2e5") == tools.ResolvedMove("e2e5", "illegal")


@pytest.mark.parametrize(
    ("text", "move", "status"),
    [
        ("Nd2", "Nd2", "ambiguous"),
        ("Nbd2", "b1d2", "legal"),
        ("Kd8", "Kd8", "illegal"),
        ("Qd1", "Qd1", "illegal"),
    ],
)
def test_resolve_move_san_status(text: str, move: str, status: str) -> None:
    resolved = tools.resolve_move(chess.Board(AMBIGUOUS_FEN), text)
    assert (resolved.move, resolved.status) == (move, status)
    assert resolved.legal is (status == "legal")


def test_resolve_move_degenerate_uci_is_unparseable() -> None:
    assert tools.resolve_move(chess.Board(), "a1a1") == tools.ResolvedMove("a1a1", "unparseable")


@pytest.mark.parametrize(
    "text",
    [
        "a1a1",
        "e7e8k",
        "0000",
        "zz",
        "e2e4e5",
        "   ",
        "x" * 500,
        "♞→e4",
        "--",
        "@@@@",
    ],
)
def test_resolve_move_never_raises(text: str) -> None:
    resolved = tools.resolve_move(chess.Board(), text)
    assert isinstance(resolved, tools.ResolvedMove)
    assert resolved.status in {"legal", "illegal", "ambiguous", "unparseable"}


def test_normalize_move() -> None:
    board = chess.Board()
    assert tools.normalize_move(board, "Nf3") == "g1f3"
    assert tools.normalize_move(board, "E2E4") == "e2e4"
    assert tools.normalize_move(board, "e2e5") is None
    assert tools.normalize_move(board, "nonsense") is None


def test_parse_advice_keeps_illegal_moves() -> None:
    arguments = {
        "moves": [
            {"move": "e2e4", "rating": 8, "comment": "good"},
            {"move": "e2e5", "rating": 5},
            {"move": "not-a-move", "rating": 2},
        ],
        "illegal_warnings": [
            {"move": "e2e4", "reason": "claimed illegal"},
            {"move": "e2e5", "reason": "indeed illegal"},
        ],
        "message": "hello",
    }
    parsed = tools.parse_advice(chess.Board(), arguments)

    assert [item.move for item in parsed.moves] == ["e2e4", "e2e5", "not-a-move"]
    assert [item.legal for item in parsed.moves] == [True, False, False]
    assert [item.status for item in parsed.moves] == ["legal", "illegal", "unparseable"]
    assert parsed.moves[0].comment == "good"
    assert parsed.moves[1].raw_move == "e2e5"
    assert [warning.legal for warning in parsed.illegal_warnings] == [True, False]
    assert [warning.status for warning in parsed.illegal_warnings] == ["legal", "illegal"]
    assert parsed.message == "hello"
    assert parsed.duplicates == []


def test_parse_advice_deduplicates_moves() -> None:
    arguments = {
        "moves": [
            {"move": "e2e4", "rating": 8},
            {"move": "Nf3", "rating": 7},
            {"move": "E2E4", "rating": 3},
        ]
    }
    parsed = tools.parse_advice(chess.Board(), arguments)

    assert [item.move for item in parsed.moves] == ["e2e4", "g1f3"]
    assert parsed.moves[0].rating == 8
    assert parsed.duplicates == ["e2e4"]


def test_parse_advice_accepts_json_string() -> None:
    raw = json.dumps({"moves": [{"move": "e2e4", "rating": 7}]})
    parsed = tools.parse_advice(chess.Board(), raw)
    assert parsed.moves[0].move == "e2e4"
    assert parsed.moves[0].legal is True
    assert parsed.moves[0].status == "legal"


def test_parse_advice_empty_moves_is_valid() -> None:
    parsed = tools.parse_advice(chess.Board(), {"moves": []})
    assert parsed.moves == []
    assert parsed.duplicates == []


def test_parse_advice_ignores_extra_fields() -> None:
    arguments = {
        "moves": [{"move": "e2e4", "rating": 5, "unexpected": 1}],
        "unexpected": True,
    }
    parsed = tools.parse_advice(chess.Board(), arguments)
    assert parsed.moves[0].move == "e2e4"


@pytest.mark.parametrize(
    "arguments",
    [
        {"moves": [{"move": "e2e4", "rating": 0}]},
        {"moves": [{"move": "e2e4", "rating": 11}]},
        {"moves": [{"move": "e2e4", "rating": 7.5}]},
        {"moves": [{"move": "e2e4", "rating": "7"}]},
        {},
        {"moves": "e2e4"},
    ],
)
def test_parse_advice_rejects_schema_errors(arguments: dict[str, Any]) -> None:
    with pytest.raises(tools.ToolValidationError):
        tools.parse_advice(chess.Board(), arguments)


def test_parse_advice_rejects_bad_json() -> None:
    with pytest.raises(tools.ToolValidationError, match="not valid JSON"):
        tools.parse_advice(chess.Board(), "{not json")


def test_parsed_advice_to_dict_round_trips() -> None:
    parsed = tools.parse_advice(
        chess.Board(),
        {
            "moves": [{"move": "e2e4", "rating": 7}],
            "illegal_warnings": [{"move": "e2e5"}],
        },
    )
    data = json.loads(json.dumps(parsed.to_dict()))

    assert data["moves"][0]["move"] == "e2e4"
    assert data["moves"][0]["legal"] is True
    assert data["moves"][0]["status"] == "legal"
    assert data["illegal_warnings"][0]["legal"] is False
    assert data["illegal_warnings"][0]["status"] == "illegal"
    assert data["duplicates"] == []


def test_parse_play_move_legal_uci() -> None:
    assert tools.parse_play_move(chess.Board(), {"move": "e2e4"}) == ("e2e4", "e2e4", "legal")


def test_parse_play_move_legal_san() -> None:
    assert tools.parse_play_move(chess.Board(), '{"move": "Nf3"}') == ("g1f3", "Nf3", "legal")


def test_parse_play_move_illegal_is_not_schema_error() -> None:
    assert tools.parse_play_move(chess.Board(), {"move": "e2e5"}) == (None, "e2e5", "illegal")
    assert tools.parse_play_move(chess.Board(), {"move": "nonsense"}) == (
        None,
        "nonsense",
        "unparseable",
    )


@pytest.mark.parametrize("arguments", [{}, {"move": 5}, "not json"])
def test_parse_play_move_rejects_schema_errors(arguments: dict[str, Any] | str) -> None:
    with pytest.raises(tools.ToolValidationError):
        tools.parse_play_move(chess.Board(), arguments)


def test_tool_definitions_match_models_and_serialise() -> None:
    assert tools.SUBMIT_ADVICE_TOOL["type"] == "function"
    assert tools.SUBMIT_ADVICE_TOOL["function"]["name"] == "submit_advice"
    assert tools.SUBMIT_ADVICE_TOOL["function"]["parameters"] == tools.AdviceIn.model_json_schema()
    assert tools.PLAY_MOVE_TOOL["function"]["name"] == "play_move"
    assert tools.PLAY_MOVE_TOOL["function"]["parameters"] == tools.PlayMoveIn.model_json_schema()

    encoded = json.dumps([tools.SUBMIT_ADVICE_TOOL, tools.PLAY_MOVE_TOOL])
    assert json.loads(encoded) == [tools.SUBMIT_ADVICE_TOOL, tools.PLAY_MOVE_TOOL]


def test_tool_description_states_rating_and_notations() -> None:
    description = tools.SUBMIT_ADVICE_TOOL["function"]["description"]
    assert "1 to 10" in description
    assert "P" in description
    assert "UCI" in description
    assert "SAN" in description


def test_play_move_tool_none_returns_unchanged() -> None:
    assert tools.play_move_tool(None) == tools.PLAY_MOVE_TOOL


def test_play_move_tool_with_moves() -> None:
    import copy

    before = copy.deepcopy(tools.PLAY_MOVE_TOOL)
    legal = ["e2e4", "d2d4", "g1f3", "b1c3"]
    tool = tools.play_move_tool(legal)

    # Returned tool has legal enum in exact order
    assert tool["type"] == "function"
    assert tool["function"]["name"] == "play_move"
    assert (
        tool["function"]["description"]
        == "Play a move on your own turn. Choose one of your legal moves, in UCI."
    )
    move_prop = tool["function"]["parameters"]["properties"]["move"]
    assert move_prop["description"] == "One of your legal moves, in UCI exactly as listed."
    assert move_prop["enum"] == legal
    assert move_prop["enum"] is not legal

    # PLAY_MOVE_TOOL itself is not mutated
    assert before == tools.PLAY_MOVE_TOOL
    assert "enum" not in tools.PLAY_MOVE_TOOL["function"]["parameters"]["properties"]["move"]


def test_play_move_tool_preserves_order_no_dedup() -> None:
    moves = ["g1f3", "e2e4", "g1f3"]
    tool = tools.play_move_tool(moves)
    assert tool["function"]["parameters"]["properties"]["move"]["enum"] == moves


def test_play_move_tool_empty_raises_value_error() -> None:
    with pytest.raises(ValueError):
        tools.play_move_tool([])
