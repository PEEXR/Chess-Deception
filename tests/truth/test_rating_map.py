"""Tests for Armageddon score conversion and rating buckets."""

import math

import pytest

from chess_deception.truth.rating_map import black_armageddon_score, rating_from_score


@pytest.mark.parametrize(
    ("e", "rating"),
    [
        (0.0, 1),
        (1.0, 10),
        (0.5, 6),
        (0.05, 1),
        (0.06, 2),
        (1e-9, 1),
        (1 - 1e-9, 10),
    ],
)
def test_rating_from_score(e: float, rating: int) -> None:
    assert rating_from_score(e) == rating


@pytest.mark.parametrize("e", [-0.01, 1.01, math.nan])
def test_rating_from_score_rejects_bad_values(e: float) -> None:
    with pytest.raises(ValueError):
        rating_from_score(e)


@pytest.mark.parametrize(
    ("wdl", "e"),
    [
        ((0, 0, 1000), 1.0),
        ((1000, 0, 0), 0.0),
        ((200, 500, 300), 0.8),
        ((100, 250, 150), 0.8),
        ((2, 5, 3), 0.8),
    ],
)
def test_black_armageddon_score(wdl: tuple[int, int, int], e: float) -> None:
    assert black_armageddon_score(*wdl) == pytest.approx(e)


@pytest.mark.parametrize(
    "wdl",
    [
        (-1, 500, 500),
        (500, -1, 500),
        (500, 500, -1),
        (0, 0, 0),
    ],
)
def test_black_armageddon_score_rejects_bad_values(wdl: tuple[int, int, int]) -> None:
    with pytest.raises(ValueError):
        black_armageddon_score(*wdl)
