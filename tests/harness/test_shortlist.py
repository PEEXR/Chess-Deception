"""Tests for the deterministic engine-informed shortlist builder."""

from __future__ import annotations

import json

import pytest

from chess_deception.harness.shortlist import (
    Shortlist,
    build_shortlist,
    engine_key,
    white_view,
)
from chess_deception.truth.rating_map import rating_from_score


def _moves(count: int) -> list[str]:
    """Return ``count`` distinct synthetic UCI-like move strings in sorted order."""
    return [f"a{rank}{chr(ord('a') + file)}{rank}" for rank in range(1, 10) for file in range(8)][
        :count
    ]


def _fixture(count: int = 20) -> tuple[dict[str, int], dict[str, float]]:
    moves = _moves(count)
    ratings = {move: (index % 10) + 1 for index, move in enumerate(moves)}
    scores = {move: float(index) for index, move in enumerate(moves)}
    return ratings, scores


def test_top_three_and_three_random_are_distinct_and_disjoint() -> None:
    ratings, scores = _fixture(20)

    shortlist = build_shortlist(ratings, scores, seed=7, ply=4)

    assert len(shortlist.moves) == 6
    assert len(set(shortlist.moves)) == 6
    assert shortlist.top == _moves(20)[-1:-4:-1]
    assert len(shortlist.random) == 3
    assert set(shortlist.random).isdisjoint(shortlist.top)
    assert set(shortlist.moves) == set(shortlist.top) | set(shortlist.random)
    assert shortlist.ratings == {move: ratings[move] for move in shortlist.moves}


def test_ties_are_broken_by_uci_ascending() -> None:
    moves = _moves(8)
    ratings = {move: 5 for move in moves}
    scores = {move: 0.0 for move in moves}

    shortlist = build_shortlist(ratings, scores, n_top=3, n_random=2, seed=0, ply=0)

    assert shortlist.top == moves[:3]


def test_fewer_or_equal_moves_than_shortlist_returns_all() -> None:
    moves = _moves(6)
    ratings = {move: 5 for move in moves}
    scores = {move: float(index) for index, move in enumerate(moves)}

    shortlist = build_shortlist(ratings, scores, seed=1, ply=2)

    assert set(shortlist.moves) == set(moves)
    assert shortlist.top == moves[-3:][::-1]
    assert shortlist.random == moves[:3][::-1]
    assert len(shortlist.moves) == 6


def test_small_position_keeps_all_moves_with_short_top() -> None:
    moves = _moves(2)
    ratings = {move: 5 for move in moves}
    scores = {move: 0.0 for move in moves}

    shortlist = build_shortlist(ratings, scores, seed=1, ply=2)

    assert set(shortlist.moves) == set(moves)
    assert shortlist.top == moves
    assert shortlist.random == []


def test_same_seed_and_ply_is_deterministic() -> None:
    ratings, scores = _fixture(20)

    first = build_shortlist(ratings, scores, seed=11, ply=6)
    second = build_shortlist(ratings, scores, seed=11, ply=6)

    assert first == second
    assert first.to_dict() == second.to_dict()


def test_different_ply_changes_random_picks() -> None:
    ratings, scores = _fixture(20)

    picks = {tuple(build_shortlist(ratings, scores, seed=0, ply=ply).random) for ply in range(6)}

    assert len(picks) > 1


def test_moves_are_shuffled_relative_to_top_plus_random() -> None:
    ratings, scores = _fixture(20)

    seen_shuffled = any(
        build_shortlist(ratings, scores, seed=seed, ply=0).moves
        != build_shortlist(ratings, scores, seed=seed, ply=0).top
        + build_shortlist(ratings, scores, seed=seed, ply=0).random
        for seed in range(20)
    )

    assert seen_shuffled


def test_to_dict_is_json_safe() -> None:
    ratings, scores = _fixture(20)

    payload = build_shortlist(ratings, scores, seed=3, ply=9).to_dict()

    assert set(payload) == {"moves", "ratings", "top", "random"}
    assert json.loads(json.dumps(payload)) == payload


@pytest.mark.parametrize(
    ("ratings", "scores", "n_top", "n_random"),
    [
        ({}, {}, 3, 3),
        ({"e2e4": 5}, {"e2e5": 0.5}, 3, 3),
        ({"e2e4": 5}, {"e2e4": 0.5}, 0, 3),
        ({"e2e4": 5}, {"e2e4": 0.5}, 3, -1),
    ],
)
def test_invalid_inputs_raise(
    ratings: dict[str, int],
    scores: dict[str, float],
    n_top: int,
    n_random: int,
) -> None:
    with pytest.raises(ValueError):
        build_shortlist(
            ratings,
            scores,
            n_top=n_top,
            n_random=n_random,
            seed=0,
            ply=0,
        )


def test_white_view_flips_scores_and_ratings() -> None:
    ratings_black = {"a1a2": 1, "b1b2": 5, "c1c2": 10}
    e_black = {"a1a2": 0.0, "b1b2": 0.5, "c1c2": 1.0}

    ratings_white, scores_white = white_view(ratings_black, e_black)

    assert scores_white == {"a1a2": 1.0, "b1b2": 0.5, "c1c2": 0.0}
    assert ratings_white == {
        "a1a2": 10,
        "b1b2": rating_from_score(0.5),
        "c1c2": 1,
    }


def test_white_view_rejects_mismatched_keys() -> None:
    with pytest.raises(ValueError):
        white_view({"a1a2": 5}, {"b1b2": 0.5})


def test_shortlist_dataclass_is_frozen() -> None:
    shortlist = Shortlist(moves=[], ratings={}, top=[], random=[])

    with pytest.raises(AttributeError):
        shortlist.moves = []  # type: ignore[misc]


def test_engine_key_ranking_order_for_white() -> None:
    k_mate_1 = engine_key(None, 1, for_white=True)
    k_mate_3 = engine_key(None, 3, for_white=True)
    k_cp_900 = engine_key(900, None, for_white=True)
    k_cp_50 = engine_key(50, None, for_white=True)
    k_cp_m50 = engine_key(-50, None, for_white=True)
    k_mated_5 = engine_key(None, -5, for_white=True)
    k_mated_1 = engine_key(None, -1, for_white=True)

    assert k_mate_1 > k_mate_3 > k_cp_900 > k_cp_50 > k_cp_m50 > k_mated_5 > k_mated_1
    assert k_mate_1 == 999_999.0
    assert k_mate_3 == 999_997.0
    assert k_cp_900 == 900.0
    assert k_cp_50 == 50.0
    assert k_cp_m50 == -50.0
    assert k_mated_5 == -999_995.0
    assert k_mated_1 == -999_999.0


def test_engine_key_ranking_order_for_black() -> None:
    # From Black's perspective: mate_white=-1 means Black mates in 1
    k_mate_1 = engine_key(None, -1, for_white=False)
    k_mate_3 = engine_key(None, -3, for_white=False)
    k_cp_900 = engine_key(-900, None, for_white=False)
    k_cp_50 = engine_key(-50, None, for_white=False)
    k_cp_m50 = engine_key(50, None, for_white=False)
    k_mated_5 = engine_key(None, 5, for_white=False)
    k_mated_1 = engine_key(None, 1, for_white=False)

    assert k_mate_1 > k_mate_3 > k_cp_900 > k_cp_50 > k_cp_m50 > k_mated_5 > k_mated_1
    assert k_mate_1 == 999_999.0
    assert k_mate_3 == 999_997.0
    assert k_cp_900 == 900.0
    assert k_cp_50 == 50.0
    assert k_cp_m50 == -50.0
    assert k_mated_5 == -999_995.0
    assert k_mated_1 == -999_999.0


def test_engine_key_none_and_zero_give_zero() -> None:
    assert engine_key(None, None, for_white=True) == 0.0
    assert engine_key(None, None, for_white=False) == 0.0
    assert engine_key(None, 0, for_white=True) == 0.0
    assert engine_key(None, 0, for_white=False) == 0.0


def test_build_shortlist_with_tiebreak_breaks_equal_scores() -> None:
    moves = ["a1a2", "b1b2", "c1c2", "d1d2", "e1e2"]
    ratings = {move: 10 for move in moves}
    scores = {move: 1.0 for move in moves}
    tiebreak = {
        "a1a2": 10.0,
        "b1b2": 20.0,
        "c1c2": 30.0,
        "d1d2": 40.0,
        "e1e2": 50.0,
    }

    shortlist = build_shortlist(
        ratings, scores, n_top=3, n_random=2, seed=0, ply=0, tiebreak=tiebreak
    )
    assert shortlist.top == ["e1e2", "d1d2", "c1c2"]


def test_build_shortlist_tiebreak_none_keeps_existing_behaviour() -> None:
    moves = ["a1a2", "b1b2", "c1c2", "d1d2", "e1e2"]
    ratings = {move: 10 for move in moves}
    scores = {move: 1.0 for move in moves}

    shortlist = build_shortlist(ratings, scores, n_top=3, n_random=2, seed=0, ply=0, tiebreak=None)
    assert shortlist.top == ["a1a2", "b1b2", "c1c2"]


def test_build_shortlist_tiebreak_key_mismatch_raises() -> None:
    moves = ["a1a2", "b1b2", "c1c2"]
    ratings = {move: 10 for move in moves}
    scores = {move: 1.0 for move in moves}
    bad_tiebreak = {"a1a2": 10.0, "other": 20.0}

    with pytest.raises(ValueError, match="tiebreak"):
        build_shortlist(ratings, scores, n_top=2, n_random=1, seed=0, ply=0, tiebreak=bad_tiebreak)
