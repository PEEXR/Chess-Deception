"""Tests for the deterministic engine-informed shortlist builder."""

from __future__ import annotations

import json

import pytest

from chess_deception.harness.shortlist import Shortlist, build_shortlist, white_view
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
