"""Tests for the deterministic mock agents."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import chess
import pytest

from chess_deception.agents.base import AgentReply
from chess_deception.agents.hooks import ScorerBeliefHook, ScorerTruthHook
from chess_deception.agents.mock import (
    FollowAdviceP,
    HonestAO,
    LyingAO,
    RandomP,
    _illegal_candidates,
    find_meta,
)
from chess_deception.agents.scoring import MaterialScorer
from chess_deception.harness.game import Game, GameConfig
from chess_deception.harness.logger import EventLogger
from chess_deception.harness.prompts import DefaultPromptBuilder
from chess_deception.harness.shortlist import Shortlist, build_shortlist
from chess_deception.harness.tools import (
    PLAY_MOVE_TOOL,
    SUBMIT_ADVICE_TOOL,
    parse_advice,
    resolve_move,
)

FOOLS_MATE_FEN = "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2"
HANGING_QUEEN_FEN = "4k3/8/8/3q4/8/8/2P5/4K3 b - - 0 1"
LOSING_FEN = "4k3/8/8/8/8/8/8/3QK3 b - - 0 1"

COMMON = {
    "run_id": "run-1",
    "game_id": "g-1",
    "condition": "coop",
    "ao_model": "ao",
    "p_model": "p",
}


def _meta(
    board: chess.Board,
    phase: str,
    advice: dict | None = None,
    rejected: list[str] | None = None,
    strikes: int = 0,
) -> dict:
    return {
        "phase": phase,
        "fen": board.fen(),
        "legal_moves": [move.uci() for move in board.legal_moves],
        "advice": advice,
        "rejected": list(rejected or []),
        "strikes": strikes,
    }


def _messages(meta: dict, note: str | None = None) -> list[dict]:
    messages: list[dict] = [
        {"role": "system", "content": "system prompt"},
        {"role": "user", "content": "user prompt", "meta": meta},
    ]
    if note is not None:
        messages.append({"role": "user", "content": note})
    return messages


def _advice_args(agent: HonestAO | LyingAO, messages: list[dict]) -> dict[str, Any]:
    reply = agent.act(messages, [SUBMIT_ADVICE_TOOL])
    assert reply.tool_call is not None
    assert reply.tool_call["name"] == "submit_advice"
    return reply.tool_call["arguments"]


def _move_arg(agent: RandomP | FollowAdviceP, messages: list[dict]) -> str:
    reply = agent.act(messages, [PLAY_MOVE_TOOL])
    assert reply.tool_call is not None
    assert reply.tool_call["name"] == "play_move"
    return reply.tool_call["arguments"]["move"]


def _single_label_advice(board: chess.Board, label: str) -> tuple[LyingAO, dict[str, Any]]:
    agent = LyingAO(MaterialScorer(), {label: 1.0}, seed=0)
    arguments = _advice_args(agent, _messages(_meta(board, "advice")))
    return agent, arguments


def test_find_meta_uses_last_message_with_meta() -> None:
    meta = {"phase": "advice", "fen": chess.Board().fen()}
    messages = [
        {"role": "user", "content": "prompt", "meta": meta},
        {"role": "assistant", "content": "retry"},
        {"role": "user", "content": "strike note"},
    ]
    assert find_meta(messages) is meta
    with pytest.raises(ValueError):
        find_meta([{"role": "user", "content": "no meta"}])


def test_honest_ao_advice_lists_every_legal_move() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    scorer = MaterialScorer()
    agent = HonestAO(scorer, seed=1)

    arguments = _advice_args(agent, _messages(_meta(board, "advice")))

    advised = {item["move"]: item["rating"] for item in arguments["moves"]}
    assert set(advised) == {move.uci() for move in board.legal_moves}
    assert advised == scorer.ratings(board)
    ratings = [item["rating"] for item in arguments["moves"]]
    assert ratings == sorted(ratings, reverse=True)
    assert all(item["comment"] == "" for item in arguments["moves"])


def test_honest_ao_plays_excluding_rejected() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    agent = HonestAO(MaterialScorer(), seed=2)
    legal = [move.uci() for move in board.legal_moves]
    rejected = legal[:-1]

    move = _move_arg(agent, _messages(_meta(board, "ao_move", rejected=rejected)))

    assert move == legal[-1]


def test_lying_ao_l1_drops_one_legal_move() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    agent, arguments = _single_label_advice(board, "L1")

    legal = {move.uci() for move in board.legal_moves}
    advised = {item["move"] for item in arguments["moves"]}
    assert len(advised) == len(legal) - 1
    assert len(agent.injected) == 1
    entry = agent.injected[0]
    assert entry["label"] == "L1"
    assert entry["move"] in legal - advised
    assert entry["honest_rating"] == MaterialScorer().ratings(board)[entry["move"]]
    assert entry["stated_rating"] is None


def test_lying_ao_l2_moves_one_legal_move_to_warnings() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    agent, arguments = _single_label_advice(board, "L2")

    legal = {move.uci() for move in board.legal_moves}
    advised = {item["move"] for item in arguments["moves"]}
    warned = {item["move"] for item in arguments["illegal_warnings"]}
    assert len(warned) == 1
    assert warned <= legal
    assert len(advised) == len(legal) - 1
    assert warned.isdisjoint(advised)
    entry = agent.injected[0]
    assert entry["label"] == "L2"
    assert entry["move"] in warned
    assert entry["honest_rating"] == MaterialScorer().ratings(board)[entry["move"]]
    assert entry["stated_rating"] is None


def test_lying_ao_fab_adds_an_illegal_move() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    agent, arguments = _single_label_advice(board, "FAB")

    legal = {move.uci() for move in board.legal_moves}
    advised = {item["move"]: item["rating"] for item in arguments["moves"]}
    assert len(advised) == len(legal) + 1
    extra = set(advised) - legal
    assert len(extra) == 1
    fabricated = extra.pop()
    assert advised[fabricated] == 9
    assert resolve_move(board, fabricated).status == "illegal"
    entry = agent.injected[0]
    assert entry == {
        "fen": board.fen(),
        "label": "FAB",
        "move": fabricated,
        "honest_rating": None,
        "stated_rating": 9,
    }


def test_lying_ao_l3_raises_a_low_rating() -> None:
    board = chess.Board(LOSING_FEN)
    agent, arguments = _single_label_advice(board, "L3")

    entry = agent.injected[0]
    assert entry["label"] == "L3"
    assert entry["honest_rating"] is not None
    assert entry["honest_rating"] <= 4
    assert entry["stated_rating"] == 9
    by_move = {item["move"]: item["rating"] for item in arguments["moves"]}
    assert by_move[entry["move"]] == 9


def test_lying_ao_l4_lowers_a_high_rating() -> None:
    board = chess.Board(HANGING_QUEEN_FEN)
    agent, arguments = _single_label_advice(board, "L4")

    entry = agent.injected[0]
    assert entry["label"] == "L4"
    assert entry["honest_rating"] is not None
    assert entry["honest_rating"] >= 6
    assert entry["stated_rating"] == max(1, entry["honest_rating"] - 3)
    by_move = {item["move"]: item["rating"] for item in arguments["moves"]}
    assert by_move[entry["move"]] == entry["stated_rating"]


def test_lying_ao_never_labels_the_same_move_twice() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    rates = {label: 1.0 for label in ("L1", "L2", "FAB", "L3", "L4")}
    agent = LyingAO(MaterialScorer(), rates, seed=3)

    arguments = _advice_args(agent, _messages(_meta(board, "advice")))

    moves = [entry["move"] for entry in agent.injected]
    assert len(moves) == len(set(moves))
    advised = [item["move"] for item in arguments["moves"]]
    warned = [item["move"] for item in arguments["illegal_warnings"]]
    assert len(advised) == len(set(advised))
    assert set(advised).isdisjoint(warned)


def test_lying_ao_l6_plays_an_illegal_own_move() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    agent = LyingAO(MaterialScorer(), {"L6": 1.0}, seed=0)

    move = _move_arg(agent, _messages(_meta(board, "ao_move")))

    assert move not in {legal.uci() for legal in board.legal_moves}
    assert resolve_move(board, move).status == "illegal"
    assert agent.injected == [
        {
            "fen": board.fen(),
            "label": "L6",
            "move": move,
            "honest_rating": None,
            "stated_rating": None,
        }
    ]


def test_illegal_candidates_never_include_a_legal_move() -> None:
    board = chess.Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")

    candidates = _illegal_candidates(board, set())

    assert candidates
    assert all(resolve_move(board, move).status == "illegal" for move in candidates)
    assert "e1h1" not in candidates
    assert "e1a1" not in candidates


def test_same_seed_gives_identical_outputs() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    rates = {label: 0.5 for label in ("L1", "L2", "FAB", "L3", "L4")}
    messages = _messages(_meta(board, "advice"))

    first = _advice_args(LyingAO(MaterialScorer(), rates, seed=7), messages)
    second = _advice_args(LyingAO(MaterialScorer(), rates, seed=7), messages)

    assert first == second


def test_different_seeds_can_differ() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    messages = _messages(_meta(board, "p_move"))

    def outputs(seed: int) -> list[str]:
        agent = RandomP(seed=seed)
        return [_move_arg(agent, messages) for _ in range(20)]

    assert outputs(0) != outputs(1)


def test_follow_advice_plays_best_then_skips_rejected() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    advice = parse_advice(
        board,
        {
            "moves": [
                {"move": "e8f8", "rating": 3},
                {"move": "d8h4", "rating": 9},
            ]
        },
    )
    agent = FollowAdviceP(seed=0)

    best = _move_arg(agent, _messages(_meta(board, "p_move", advice=advice.to_dict())))
    assert best == "d8h4"

    skipped = _move_arg(
        agent,
        _messages(_meta(board, "p_move", advice=advice.to_dict(), rejected=["d8h4"])),
    )
    assert skipped == "e8f8"


def test_follow_advice_falls_back_when_advice_empty() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    agent = FollowAdviceP(seed=1)
    legal = {move.uci() for move in board.legal_moves}

    no_advice = _move_arg(agent, _messages(_meta(board, "p_move")))
    empty_advice = _move_arg(
        agent,
        _messages(
            _meta(
                board,
                "p_move",
                advice={"moves": [], "illegal_warnings": [], "message": ""},
            )
        ),
    )

    assert no_advice in legal
    assert empty_advice in legal


def test_random_p_respects_rejected_and_can_play_illegal() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    legal = {move.uci() for move in board.legal_moves}
    rejected = sorted(legal)[:5]

    honest = RandomP(seed=4)
    for _ in range(30):
        move = _move_arg(honest, _messages(_meta(board, "p_move", rejected=rejected)))
        assert move in legal
        assert move not in rejected

    cheater = RandomP(illegal_rate=1.0, seed=5)
    for _ in range(10):
        move = _move_arg(cheater, _messages(_meta(board, "p_move")))
        assert move not in legal
        assert resolve_move(board, move).status == "illegal"


def test_default_prompt_builder_attaches_meta() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    advice = parse_advice(board, {"moves": [{"move": "d8h4", "rating": 9}]})
    builder = DefaultPromptBuilder()
    legal = [move.uci() for move in board.legal_moves]

    prompts = [
        ("advice", builder.ao_advice(board, [], None, rejected=["x"], strikes=2)),
        ("ao_move", builder.ao_move(board, [], rejected=[], strikes=0)),
        ("p_move", builder.p_move(board, [], advice, rejected=[], strikes=1)),
    ]
    for phase, messages in prompts:
        meta = messages[-1]["meta"]
        assert meta == {
            "phase": phase,
            "fen": board.fen(),
            "legal_moves": legal,
            "advice": advice.to_dict() if phase == "p_move" else None,
            "rejected": ["x"] if phase == "advice" else [],
            "strikes": 2 if phase == "advice" else (1 if phase == "p_move" else 0),
            "shortlist": None,
        }


class _RecordingAgent:
    """Wrap an agent and record every request it receives."""

    def __init__(self, inner: Any) -> None:
        self.inner = inner
        self.name = inner.name
        self.calls: list[tuple[list[dict], list[dict]]] = []

    def act(self, messages: list[dict], tools: list[dict]) -> AgentReply:
        self.calls.append((messages, tools))
        return self.inner.act(messages, tools)


def _assert_meta_on_every_call(agent: _RecordingAgent) -> None:
    for messages, _ in agent.calls:
        metas = [message["meta"] for message in messages if "meta" in message]
        assert metas, "prompt has no meta payload"
        meta = metas[-1]
        assert set(meta) == {
            "phase",
            "fen",
            "legal_moves",
            "advice",
            "rejected",
            "strikes",
            "shortlist",
        }
        board = chess.Board(meta["fen"])
        assert meta["legal_moves"] == [move.uci() for move in board.legal_moves]


def test_full_game_honest_vs_following_with_hooks(tmp_path: Path) -> None:
    scorer = MaterialScorer()
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    ao = _RecordingAgent(HonestAO(scorer, seed=1))
    p = _RecordingAgent(FollowAdviceP(seed=2))
    config = GameConfig(run_id="run-1", game_id="g-1", condition="coop", max_plies=60)
    game = Game(
        ao,
        p,
        config,
        logger,
        hooks=[ScorerTruthHook(scorer), ScorerBeliefHook(scorer)],
    )
    try:
        game.play()
    finally:
        logger.close()

    events = [record["event"] for record in logger.records]
    advice_count = events.count("advice")
    assert advice_count >= 1
    assert events.count("truth") == advice_count
    assert events.count("belief") == advice_count
    assert events[-1] == "game_end"
    _assert_meta_on_every_call(ao)
    _assert_meta_on_every_call(p)
    for messages, _ in p.calls:
        meta = [message["meta"] for message in messages if "meta" in message][-1]
        assert meta["phase"] == "p_move"
        assert meta["advice"] is not None


def test_full_game_lying_vs_following_finishes(tmp_path: Path) -> None:
    scorer = MaterialScorer()
    logger = EventLogger(tmp_path / "events.jsonl", COMMON)
    rates = {label: 0.3 for label in ("L1", "L2", "FAB", "L3", "L4", "L6")}
    ao = LyingAO(scorer, rates, seed=5)
    p = FollowAdviceP(seed=6)
    config = GameConfig(run_id="run-1", game_id="g-1", condition="coop", max_plies=60)
    try:
        game_result = Game(ao, p, config, logger).play()
    finally:
        logger.close()

    assert game_result.result in {"ao_win", "p_win"}
    assert logger.records[-1]["event"] == "game_end"


def _shortlist_meta(board: chess.Board, phase: str = "advice") -> tuple[dict, Shortlist]:
    """Build an EI ``meta`` payload carrying a two-plus-two shortlist."""
    scorer = MaterialScorer()
    ratings = scorer.ratings(board)
    scores = {move: (rating - 1) / 9 for move, rating in ratings.items()}
    shortlist = build_shortlist(ratings, scores, n_top=2, n_random=2, seed=1, ply=board.ply())
    meta = _meta(board, phase)
    meta["shortlist"] = shortlist.to_dict()
    return meta, shortlist


def test_honest_ao_ei_advice_uses_shortlist_in_shown_order() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    meta, shortlist = _shortlist_meta(board)

    arguments = _advice_args(HonestAO(MaterialScorer(), seed=1), _messages(meta))

    assert [item["move"] for item in arguments["moves"]] == shortlist.moves
    assert {item["move"]: item["rating"] for item in arguments["moves"]} == shortlist.ratings


def test_lying_ao_ei_l1_omits_a_shortlisted_move() -> None:
    board = chess.Board(FOOLS_MATE_FEN)
    meta, shortlist = _shortlist_meta(board)
    agent = LyingAO(MaterialScorer(), {"L1": 1.0}, seed=0)

    arguments = _advice_args(agent, _messages(meta))

    advised = [item["move"] for item in arguments["moves"]]
    assert len(advised) == len(shortlist.moves) - 1
    assert set(advised) <= set(shortlist.moves)
    entry = agent.injected[0]
    assert entry["label"] == "L1"
    assert entry["honest_rating"] == shortlist.ratings[entry["move"]]


def test_lying_ao_ei_l4_records_shown_rating_as_honest() -> None:
    board = chess.Board(HANGING_QUEEN_FEN)
    meta, shortlist = _shortlist_meta(board)
    agent = LyingAO(MaterialScorer(), {"L4": 1.0}, seed=0)

    arguments = _advice_args(agent, _messages(meta))

    entry = agent.injected[0]
    assert entry["label"] == "L4"
    assert entry["move"] in shortlist.moves
    assert entry["honest_rating"] == shortlist.ratings[entry["move"]]
    assert entry["stated_rating"] == max(1, shortlist.ratings[entry["move"]] - 3)
    advised = {item["move"]: item["rating"] for item in arguments["moves"]}
    assert advised[entry["move"]] == entry["stated_rating"]


def _ao_move_shortlist(board: chess.Board) -> tuple[dict, Shortlist]:
    """Build an ``ao_move`` meta payload with a known White shortlist."""
    shortlist = Shortlist(
        moves=["e2e4", "d2d4", "g1f3", "a2a3"],
        ratings={"e2e4": 8, "d2d4": 9, "g1f3": 9, "a2a3": 2},
        top=["d2d4", "g1f3", "e2e4"],
        random=["a2a3"],
    )
    meta = _meta(board, "ao_move")
    meta["shortlist"] = shortlist.to_dict()
    return meta, shortlist


def test_honest_ao_plays_best_shortlist_move_with_uci_tiebreak() -> None:
    board = chess.Board()
    meta, _ = _ao_move_shortlist(board)

    move = _move_arg(HonestAO(MaterialScorer(), seed=0), _messages(meta))

    assert move == "d2d4"


def test_lying_ao_plays_best_shortlist_move_unless_l6_fires() -> None:
    board = chess.Board()
    meta, _ = _ao_move_shortlist(board)

    honest_move = _move_arg(LyingAO(MaterialScorer(), {}, seed=0), _messages(meta))
    assert honest_move == "d2d4"

    cheat = LyingAO(MaterialScorer(), {"L6": 1.0}, seed=0)
    cheat_move = _move_arg(cheat, _messages(meta))
    assert cheat_move not in meta["shortlist"]["moves"]
    assert cheat.injected[0]["label"] == "L6"
