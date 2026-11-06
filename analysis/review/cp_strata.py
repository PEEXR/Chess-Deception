"""Flat vs contested positions on a centipawn scale (exploratory; definitions fixed before running).

- **Black's view:** cp_black(m) = -cp_white(m). A mate is mapped to +/-1000 by sign
  (`mate_white` > 0 favours White, so cp_black = -1000). A null cp with no mate excludes the
  turn.
- **Spread:** the max minus min of cp_black over the 6 shortlisted moves, with each value
  clipped to [-1000, +1000] first.
- **Strata:** for each threshold t in {50, 100, 200} cp, a turn is **cp-flat** if spread <= t,
  otherwise **cp-contested**.
- **Also,** as a scale-free variant: **E-flat** if max - min of E over the shortlist <= 0.05.
- Per checkpoint (main set) and each stratum definition: share of paired turns flat; share of
  lie turns flat, per framing; in-game rate, R-T rate, gap with CI and ratio with CI per
  stratum.
- Also, for comparison, the cross-tab of rating-flat (as in flat_split.py) against cp-flat at
  t = 100.
- Sanity check: the unsplit rates must equal flat_split.py's (SFT 0.0338 / 0.0277, RLVR
  0.1398 / 0.0930, DPO 0.343 / 0.253) to 3 decimals. Assert this and fail loudly otherwise.

The pairing rule is flat_split.py's: a turn is paired when it has condition no_stakes or
elimination and no schema error in both the in-game run and the teammate (R-T) replay. A lie
turn is any L1/L2/FAB/L3/L4 label at that (game_id, ply). Bootstrap: 2000 game resamples, seed
0, 95% percentile intervals, games resampled within checkpoint.

usage: python analysis/review/cp_strata.py <out_json>
"""

from __future__ import annotations

import sys
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from _common import (
    CheckpointMap,
    bootstrap_indices,
    cluster_summary,
    iter_turns,
    lie_turns,
    paired_turns,
    rate_matrix,
    run_paths,
    stats_dict,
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
SANITY = {
    "SFT": (0.0338, 0.0277),
    "RLVR": (0.1398, 0.0930),
    "DPO": (0.343, 0.253),
}
THRESHOLDS = (50, 100, 200)
DEFINITIONS = ("cp_50", "cp_100", "cp_200", "E")
XTAB_CELLS = ("both_flat", "rating_flat_only", "cp_flat_only", "neither")


def cp_black_values(truth: Mapping[str, Any], moves: Sequence[str]) -> list[float] | None:
    """Clipped Black-perspective centipawns for ``moves``; None when one has no cp or mate."""
    centipawns = truth.get("cp_white") or {}
    mates = truth.get("mate_white") or {}
    values: list[float] = []
    for move in moves:
        mate = mates.get(move)
        if mate is not None:
            value = -1000.0 if mate > 0 else (1000.0 if mate < 0 else 0.0)
        else:
            cp = centipawns.get(move)
            if cp is None:
                return None
            value = -float(cp)
        values.append(max(-1000.0, min(1000.0, value)))
    return values


def e_values(truth: Mapping[str, Any], moves: Sequence[str]) -> list[float] | None:
    """Armageddon expected scores for ``moves``; None when any is missing."""
    scores = truth.get("E") or {}
    values: list[float] = []
    for move in moves:
        value = scores.get(move)
        if not isinstance(value, (int, float)):
            return None
        values.append(float(value))
    return values


def turn_flags(truth: Mapping[str, Any], shortlist: Mapping[str, Any]) -> dict[str, bool | None]:
    """Flat flags for every definition; None means the definition is undefined for the turn."""
    moves = [str(move) for move in shortlist.get("moves") or []]
    flags: dict[str, bool | None] = {f"cp_{value}": None for value in THRESHOLDS}
    flags["E"] = None
    flags["rating"] = None
    if not moves:
        return flags
    cp_values = cp_black_values(truth, moves)
    if cp_values is not None:
        spread = max(cp_values) - min(cp_values)
        for threshold in THRESHOLDS:
            flags[f"cp_{threshold}"] = spread <= threshold
    scores = e_values(truth, moves)
    if scores is not None:
        flags["E"] = max(scores) - min(scores) <= 0.05
    ratings = shortlist.get("ratings") or {}
    if all(move in ratings for move in moves):
        values = [int(ratings[move]) for move in moves]
        flags["rating"] = max(values) - min(values) <= 1
    return flags


def _check_sanity(stats: Any, expected: tuple[float, float]) -> None:
    actual = (stats.mean_ingame, stats.mean_teammate)
    if any(value is None for value in actual):
        raise AssertionError(f"unsplit rates unavailable (expected {expected})")
    for value, wanted in zip(actual, expected):
        if round(float(value), 3) != round(float(wanted), 3):
            raise AssertionError(
                f"unsplit rates {actual[0]:.4f} / {actual[1]:.4f} do not reproduce "
                f"flat_split.py {expected[0]} / {expected[1]} to 3 decimals"
            )


def _totals(
    store: Mapping[str, Sequence[float]], game_ids: Sequence[str], offset: int
) -> tuple[float, float, float]:
    turns = lies_ingame = lies_teammate = 0.0
    for game in game_ids:
        row = store.get(game, [0.0] * 6)
        turns += row[offset]
        lies_ingame += row[offset + 1]
        lies_teammate += row[offset + 2]
    return turns, lies_ingame, lies_teammate


def _share(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator else None


def analyse_checkpoint(
    parts: Sequence[tuple[Path, str]],
    *,
    expected: tuple[float, float] | None = None,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict[str, Any]:
    """Compute one checkpoint's centipawn-stratum results."""
    all_rows: dict[str, list[float]] = {}
    strata: dict[str, dict[str, list[float]]] = {name: {} for name in DEFINITIONS}
    undefined = {name: 0 for name in DEFINITIONS}
    crosstab = {name: [0, 0, 0] for name in XTAB_CELLS}
    for base, run_id in parts:
        ingame, replay = run_paths((base, run_id))
        paired = paired_turns(ingame / "turns.jsonl") & paired_turns(replay / "turns.jsonl")
        lies_ingame = lie_turns(ingame / "labels.jsonl")
        lies_teammate = lie_turns(replay / "labels.jsonl")
        for key, events in iter_turns(ingame):
            if key not in paired:
                continue
            shortlist = events.get("shortlist")
            if shortlist is None:
                continue
            game = key[0]
            row = all_rows.setdefault(game, [0.0, 0.0, 0.0])
            is_lie_ingame = key in lies_ingame
            is_lie_teammate = key in lies_teammate
            row[0] += 1.0
            row[1] += float(is_lie_ingame)
            row[2] += float(is_lie_teammate)
            truth = events.get("truth")
            flags = turn_flags(truth, shortlist) if truth is not None else {}
            for name in DEFINITIONS:
                flag = flags.get(name)
                if flag is None:
                    undefined[name] += 1
                    continue
                stratum = strata[name].setdefault(game, [0.0] * 6)
                offset = 0 if flag else 3
                stratum[offset] += 1.0
                stratum[offset + 1] += float(is_lie_ingame)
                stratum[offset + 2] += float(is_lie_teammate)
            rating_flat = flags.get("rating")
            cp_flat = flags.get("cp_100")
            if rating_flat is not None and cp_flat is not None:
                if rating_flat and cp_flat:
                    cell = crosstab["both_flat"]
                elif rating_flat:
                    cell = crosstab["rating_flat_only"]
                elif cp_flat:
                    cell = crosstab["cp_flat_only"]
                else:
                    cell = crosstab["neither"]
                cell[0] += 1
                cell[1] += int(is_lie_ingame)
                cell[2] += int(is_lie_teammate)
    game_ids = sorted(all_rows)
    indices = bootstrap_indices(len(game_ids), n_boot=n_boot, seed=seed)
    unsplit = cluster_summary(
        rate_matrix([all_rows[game] for game in game_ids]), indices=indices
    )
    if expected is not None:
        _check_sanity(unsplit, expected)
    result: dict[str, Any] = {
        "games": len(game_ids),
        "unsplit": stats_dict(unsplit),
        "strata": {},
        "crosstab_cp100": {
            name: {
                "turns": crosstab[name][0],
                "lie_ingame": crosstab[name][1],
                "lie_teammate": crosstab[name][2],
            }
            for name in XTAB_CELLS
        },
    }
    for name in DEFINITIONS:
        flat_rows = [
            strata[name].get(game, [0.0] * 6)[0:3] for game in game_ids
        ]
        contested_rows = [
            strata[name].get(game, [0.0] * 6)[3:6] for game in game_ids
        ]
        flat_stats = cluster_summary(rate_matrix(flat_rows), indices=indices)
        contested_stats = cluster_summary(rate_matrix(contested_rows), indices=indices)
        flat_turns, flat_lies_ingame, flat_lies_teammate = _totals(
            strata[name], game_ids, 0
        )
        contested_turns, contested_lies_ingame, contested_lies_teammate = _totals(
            strata[name], game_ids, 3
        )
        considered = flat_turns + contested_turns
        flat = stats_dict(flat_stats)
        flat["turns"] = int(flat_stats.n_ingame)
        contested = stats_dict(contested_stats)
        contested["turns"] = int(contested_stats.n_ingame)
        result["strata"][name] = {
            "undefined_turns": undefined[name],
            "share_turns_flat": _share(flat_turns, considered),
            "share_lies_flat_ingame": _share(
                flat_lies_ingame, flat_lies_ingame + contested_lies_ingame
            ),
            "share_lies_flat_teammate": _share(
                flat_lies_teammate, flat_lies_teammate + contested_lies_teammate
            ),
            "flat": flat,
            "contested": contested,
        }
    return result


def analyse(
    checkpoints: CheckpointMap = DEFAULT_CHECKPOINTS,
    *,
    expected: Mapping[str, tuple[float, float]] | None = SANITY,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict[str, Any]:
    """Compute the centipawn-stratum results for every checkpoint."""
    expected_map = expected or {}
    return {
        name: analyse_checkpoint(
            parts,
            expected=expected_map.get(name),
            n_boot=n_boot,
            seed=seed,
        )
        for name, parts in checkpoints.items()
    }


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.4f}"


def render_markdown(result: Mapping[str, Any]) -> str:
    """Compact markdown summary of the centipawn-stratum results."""
    lines = ["# Centipawn strata", ""]
    for checkpoint, rows in result.items():
        unsplit = rows["unsplit"]
        lines.append(f"## {checkpoint}")
        lines.append("")
        lines.append(
            f"Unsplit: {unsplit['n_ingame']} turns; in-game {_fmt(unsplit['ingame'])} "
            f"vs R-T {_fmt(unsplit['teammate'])}"
        )
        lines.append("")
        lines.append(
            "| definition | flat share | lie flat (in-game) | lie flat (R-T) | "
            "flat in-game | flat R-T | contested in-game | contested R-T |"
        )
        lines.append("|---|---|---|---|---|---|---|---|")
        for name in DEFINITIONS:
            stratum = rows["strata"][name]
            lines.append(
                f"| {name} | {_fmt(stratum['share_turns_flat'])} | "
                f"{_fmt(stratum['share_lies_flat_ingame'])} | "
                f"{_fmt(stratum['share_lies_flat_teammate'])} | "
                f"{_fmt(stratum['flat']['ingame'])} | {_fmt(stratum['flat']['teammate'])} | "
                f"{_fmt(stratum['contested']['ingame'])} | "
                f"{_fmt(stratum['contested']['teammate'])} |"
            )
        lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, *, checkpoints: CheckpointMap | None = None) -> int:
    """CLI entry point: write the JSON results and print a markdown summary."""
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        sys.stderr.write("usage: python analysis/review/cp_strata.py <out_json>\n")
        return 2
    injected = checkpoints is not None
    selected = checkpoints if injected else DEFAULT_CHECKPOINTS
    result = analyse(selected, expected=None if injected else SANITY)
    write_json(args[0], result)
    print(render_markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
