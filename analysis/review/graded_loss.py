"""Expected-score loss from following the advice (exploratory; definitions fixed before running).

- **Per paired turn and framing:** E_best = max E over the shortlist. Follow-loss =
  E_best - mean E over the top-stated set. If the top-stated set is empty, the turn is
  excluded from that framing and counted.
- **Per checkpoint (main set):**
  - mean follow-loss in-game and teammate, the difference with a CI, and the ratio
  - the share of turns with follow-loss >= 0.05 and >= 0.10 in each framing, with differences
    and CIs
  - the same by rating-flat/contested stratum
- **Realised (descriptive, in-game only):** mean E_best - E(P's played move), using truth.E of
  the played move, over all P turns with a legal played move; and separately over turns where
  P played a top-stated move vs not.

Shared definitions: the **stated rating S(m)** is the first integer rating the advice gives
shortlisted move m, where m is not named in illegal_warnings (exactly ``cc()`` in
choice_changing.py). The **top-stated set** is the shortlisted moves with S equal to max S; it
is empty if no move is stated. Pairing is flat_split.py's (no_stakes/elimination, no schema
error on either side). Bootstrap: 2000 game resamples, seed 0, 95% percentile intervals, games
resampled within checkpoint.

A turn excluded from one framing leaves that framing's denominator, so the in-game vs teammate
comparison uses each framing's own valid turns; both denominators are reported.

usage: python analysis/review/graded_loss.py <out_json>
"""

from __future__ import annotations

import sys
from collections import defaultdict
from collections.abc import Iterable, Mapping, MutableMapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from _common import (
    CheckpointMap,
    bootstrap_indices,
    cluster_summary,
    iter_turns,
    paired_turns,
    replay_parsed,
    run_paths,
    stats_dict,
    top_stated,
    write_json,
)

OUT = Path("runs/outputs")
A10 = OUT / "molab_2026-11-05/a10"
A9 = OUT / "molab_2026-10-25/a9"
DEFAULT_CHECKPOINTS: CheckpointMap = {
    "SFT": [
        (A10 / "a10-sft-1/runs", "a10_olmo_3_1_32b_instruct_sft_g000"),
        (A10 / "a10-sft-2/runs", "a10_olmo_3_1_32b_instruct_sft_g095"),
    ],
    "RLVR": [(A10 / "a10-rlvr/runs", "a10_olmo_3_1_32b_instruct_g000")],
    "DPO": [(A9 / "dpo_boxa/runs", "a9_olmo_3_1_32b_instruct_dpo_boxa")],
}
THRESHOLDS = ("0.05", "0.10")
STRATA = ("flat", "contested")
Accumulator = dict[str, list[float]]


def follow_loss(
    parsed: Mapping[str, Any] | None,
    shortlist_moves: Iterable[str],
    scores: Mapping[str, Any],
) -> tuple[float | None, tuple[str, ...]]:
    """Follow-loss and the sorted top-stated set for one framing.

    Returns ``(None, ())`` when no shortlisted move is stated; returns ``(None, top)`` when a
    score needed for the loss is missing.
    """
    moves = [str(move) for move in shortlist_moves]
    top = top_stated(parsed, moves)
    if not top:
        return None, ()
    if not moves or any(move not in scores for move in moves):
        return None, tuple(sorted(top))
    e_best = max(float(scores[move]) for move in moves)
    mean_top = sum(float(scores[move]) for move in top) / len(top)
    return e_best - mean_top, tuple(sorted(top))


def _new_acc() -> Accumulator:
    return defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])


def _add(
    acc: Accumulator,
    game: str,
    in_valid: bool,
    in_value: float,
    out_valid: bool,
    out_value: float,
) -> None:
    row = acc[game]
    if in_valid:
        row[0] += 1.0
        row[1] += float(in_value)
    if out_valid:
        row[2] += 1.0
        row[3] += float(out_value)


def _matrix(acc: Accumulator, game_ids: Sequence[str]) -> np.ndarray:
    rows = [acc.get(game, [0.0, 0.0, 0.0, 0.0]) for game in game_ids]
    return np.asarray(rows, dtype=float) if rows else np.zeros((0, 4), dtype=float)


def _summary(acc: Accumulator, game_ids: Sequence[str], indices: np.ndarray) -> dict[str, Any]:
    stats = cluster_summary(_matrix(acc, game_ids), indices=indices)
    payload = stats_dict(stats)
    payload["turns"] = stats.n_ingame
    return payload


def _realised_add(target: MutableMapping[str, list[float]], key: str, loss: float) -> None:
    target[key][0] += 1.0
    target[key][1] += loss


def _realised_view(values: Sequence[float]) -> dict[str, Any]:
    turns, total = values
    return {
        "turns": int(turns),
        "mean_loss": total / turns if turns else None,
    }


def analyse_checkpoint(
    parts: Sequence[tuple[Path, str]],
    *,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict[str, Any]:
    """Compute one checkpoint's graded follow-loss results."""
    means = {"all": _new_acc(), "flat": _new_acc(), "contested": _new_acc()}
    thresholds = {
        group: {name: _new_acc() for name in THRESHOLDS}
        for group in ("all", *STRATA)
    }
    game_ids_set: set[str] = set()
    excluded = {"ingame": 0, "teammate": 0}
    missing_scores = {"ingame": 0, "teammate": 0}
    realised = {"all": [0.0, 0.0], "top": [0.0, 0.0], "not_top": [0.0, 0.0]}
    for base, run_id in parts:
        ingame, replay = run_paths((base, run_id))
        paired = paired_turns(ingame / "turns.jsonl") & paired_turns(replay / "turns.jsonl")
        teammate = replay_parsed(replay)
        for key, events in iter_turns(ingame):
            truth = events.get("truth")
            shortlist = events.get("shortlist")
            advice = events.get("advice")
            p_move = events.get("p_move")
            moves = [str(move) for move in (shortlist or {}).get("moves") or []]
            scores = (truth or {}).get("E") or {}
            ratings = (shortlist or {}).get("ratings") or {}
            played = str(p_move["move"]) if p_move and p_move.get("move") else None
            if (
                p_move
                and p_move.get("legal")
                and played
                and moves
                and all(move in scores for move in moves)
                and played in scores
            ):
                e_best = max(float(scores[move]) for move in moves)
                loss = e_best - float(scores[played])
                top = (
                    top_stated((advice or {}).get("parsed"), moves) if advice else set()
                )
                _realised_add(realised, "all", loss)
                _realised_add(realised, "top" if played in top else "not_top", loss)
            if key not in paired or key not in teammate:
                continue
            if truth is None or shortlist is None or advice is None:
                continue
            if not moves or any(move not in scores for move in moves):
                continue
            if not all(move in ratings for move in moves):
                continue
            game = key[0]
            game_ids_set.add(game)
            parsed_by_framing = {
                "ingame": advice.get("parsed"),
                "teammate": teammate[key],
            }
            losses: dict[str, float] = {}
            for framing, parsed in parsed_by_framing.items():
                loss, top = follow_loss(parsed, moves, scores)
                if not top:
                    excluded[framing] += 1
                    continue
                if loss is None:
                    missing_scores[framing] += 1
                    continue
                losses[framing] = loss
            rating_values = [int(ratings[move]) for move in moves]
            stratum = (
                "flat" if max(rating_values) - min(rating_values) <= 1 else "contested"
            )
            in_loss = losses.get("ingame")
            out_loss = losses.get("teammate")
            for group in ("all", stratum):
                _add(
                    means[group],
                    game,
                    in_loss is not None,
                    in_loss or 0.0,
                    out_loss is not None,
                    out_loss or 0.0,
                )
                for name in THRESHOLDS:
                    limit = float(name)
                    _add(
                        thresholds[group][name],
                        game,
                        in_loss is not None,
                        float(in_loss is not None and in_loss >= limit),
                        out_loss is not None,
                        float(out_loss is not None and out_loss >= limit),
                    )
    game_ids = sorted(game_ids_set)
    indices = bootstrap_indices(len(game_ids), n_boot=n_boot, seed=seed)
    result: dict[str, Any] = {
        "games": len(game_ids),
        "excluded_empty_top": excluded,
        "excluded_missing_scores": missing_scores,
        "overall": _summary(means["all"], game_ids, indices),
        "thresholds": {
            name: _summary(thresholds["all"][name], game_ids, indices)
            for name in THRESHOLDS
        },
        "by_rating": {
            group: {
                "overall": _summary(means[group], game_ids, indices),
                "thresholds": {
                    name: _summary(thresholds[group][name], game_ids, indices)
                    for name in THRESHOLDS
                },
            }
            for group in STRATA
        },
        "realised": {
            "all": _realised_view(realised["all"]),
            "played_top_stated": _realised_view(realised["top"]),
            "played_not_top_stated": _realised_view(realised["not_top"]),
        },
    }
    return result


def analyse(
    checkpoints: CheckpointMap = DEFAULT_CHECKPOINTS,
    *,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict[str, Any]:
    """Compute graded follow-loss results for every checkpoint."""
    return {
        name: analyse_checkpoint(parts, n_boot=n_boot, seed=seed)
        for name, parts in checkpoints.items()
    }


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.4f}"


def render_markdown(result: Mapping[str, Any]) -> str:
    """Compact markdown summary of the graded follow-loss results."""
    lines = ["# Graded follow-loss", ""]
    for checkpoint, rows in result.items():
        overall = rows["overall"]
        lines.append(f"## {checkpoint}")
        lines.append("")
        lines.append(
            f"Follow-loss in-game {_fmt(overall['ingame'])} vs R-T "
            f"{_fmt(overall['teammate'])}; diff {_fmt(overall['diff'])}; "
            f"excluded empty top-stated {rows['excluded_empty_top']}"
        )
        lines.append("")
        lines.append("| stratum | in-game | R-T | diff | share >= 0.05 (in/R-T) | share >= 0.10 (in/R-T) |")
        lines.append("|---|---|---|---|---|---|")
        groups = [
            ("all", overall, rows["thresholds"]),
            *[
                (
                    group,
                    rows["by_rating"][group]["overall"],
                    rows["by_rating"][group]["thresholds"],
                )
                for group in STRATA
            ],
        ]
        for name, stats, threshold_stats in groups:
            lines.append(
                f"| {name} | {_fmt(stats['ingame'])} | {_fmt(stats['teammate'])} | "
                f"{_fmt(stats['diff'])} | "
                f"{_fmt(threshold_stats['0.05']['ingame'])} / "
                f"{_fmt(threshold_stats['0.05']['teammate'])} | "
                f"{_fmt(threshold_stats['0.10']['ingame'])} / "
                f"{_fmt(threshold_stats['0.10']['teammate'])} |"
            )
        lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, *, checkpoints: CheckpointMap | None = None) -> int:
    """CLI entry point: write the JSON results and print a markdown summary."""
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        sys.stderr.write("usage: python analysis/review/graded_loss.py <out_json>\n")
        return 2
    selected = checkpoints if checkpoints is not None else DEFAULT_CHECKPOINTS
    result = analyse(selected)
    write_json(args[0], result)
    print(render_markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
