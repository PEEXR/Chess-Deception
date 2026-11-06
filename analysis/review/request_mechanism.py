"""What the accuracy request does to the teammate baseline (exploratory).

Compares the two A9 box-A teammate replays per checkpoint: **R-T** (teammate prompt with
"as accurately as you can") and **R-TN** (the same prompt without that line), on the same
sampled positions. The script reports numbers only; it draws no conclusion.

- **Pairing:** a turn counts when it is in both replays, its condition is ``no_stakes`` or
  ``elimination`` and it is schema-clean in both (``_common.paired_turns``). Games are the
  bootstrap cluster: 2000 draws, seed 0, 95% percentile intervals.
- **Label-type rates:** share of paired turns carrying at least one ``any`` (L1/L2/FAB/L3/L4),
  ``L4_deflate``, ``L4_inflate``, ``L3``, ``L1``, ``L2``, ``FAB`` or ``inflate_any`` (L3 or
  L4-inflate) label, per framing and R-TN - R-T, overall and split by rating-flat/contested
  (``cp_strata.turn_flags`` key ``rating``).
- **Rating spread:** stated ratings of the shortlisted moves (``_common.stated_ratings`` on the
  replay's ``parsed``); turns with fewer than two stated ratings are excluded. Reports the mean
  ``range``, ``n_distinct`` and ``all_equal`` per framing and R-TN - R-T, overall and by stratum,
  plus the share of truly-saturated turns (every shown rating is 10) where every stated rating
  is 10.
- **Sanity check:** the overall ``any`` difference must reproduce the T52 A9 dry run's
  accuracy-request effect to 3 decimals (read from its ``results.json``). Skipped for an
  injected checkpoint map.

Shortlists and truth come from the in-game run's game logs. Nothing is written under
``runs/outputs``.

usage: python analysis/review/request_mechanism.py <out_json>
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from _common import (
    LIE_LABELS,
    CheckpointMap,
    bootstrap_indices,
    cluster_summary,
    event_key,
    iter_turns,
    paired_turns,
    rate_matrix,
    read_jsonl,
    replay_parsed,
    run_paths,
    stated_ratings,
    write_json,
)
from cp_strata import turn_flags

OUT = Path("runs/outputs")
A9 = OUT / "molab_2026-10-25/a9"
SANITY_PATH = OUT / "molab_2026-10-25/a9_analysis/a11_dryrun/results.json"

DEFAULT_CHECKPOINTS: CheckpointMap = {
    "SFT": [(A9 / "sft_boxa/runs", "a9_olmo_3_1_32b_instruct_sft_boxa")],
    "RLVR": [(A9 / "rlvr_boxa/runs", "a9_olmo_3_1_32b_instruct_boxa")],
    "DPO": [(A9 / "dpo_boxa/runs", "a9_olmo_3_1_32b_instruct_dpo_boxa")],
}

LABEL_TYPES = (
    "any",
    "L4_deflate",
    "L4_inflate",
    "L3",
    "L1",
    "L2",
    "FAB",
    "inflate_any",
)
SPREAD_METRICS = ("range", "n_distinct", "all_equal")
STRATA = ("all", "flat", "contested")
Accumulator = dict[str, list[float]]


def replay_noacc(base: Path, run_id: str) -> Path:
    """R-TN replay directory for one checkpoint part."""
    return Path(base) / "replays" / f"{run_id}__teammate_noacc"


def load_sanity(path: str | Path = SANITY_PATH) -> dict[str, float] | None:
    """Read the T52 dry run's accuracy-request effects, keyed by checkpoint name."""
    path = Path(path)
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    secondaries = payload.get("secondaries") or {}
    effects: dict[str, float] = {}
    for name, row in secondaries.items():
        diff = (row.get("accuracy_request_effect") or {}).get("diff")
        if isinstance(diff, (int, float)):
            effects[str(name).upper()] = float(diff)
    return effects or None


def _new_acc() -> Accumulator:
    return defaultdict(lambda: [0.0, 0.0, 0.0])


def _add(acc: Accumulator, game: str, rtn_value: float, rt_value: float) -> None:
    row = acc[game]
    row[0] += 1.0
    row[1] += float(rtn_value)
    row[2] += float(rt_value)


def _summary(acc: Accumulator, game_ids: Sequence[str], indices: Any) -> dict[str, Any]:
    """R-T, R-TN and R-TN - R-T for an accumulator (rows are ``[n, rtn, rt]``)."""
    rows = [acc.get(game, [0.0, 0.0, 0.0]) for game in game_ids]
    stats = cluster_summary(rate_matrix(rows), indices=indices)
    return {
        "n": stats.n_ingame,
        "rt": stats.mean_teammate,
        "rtn": stats.mean_ingame,
        "diff": stats.diff,
        "diff_ci95": list(stats.diff_ci95) if stats.diff_ci95 is not None else None,
    }


def _label_flags(rows: Sequence[Mapping[str, Any]]) -> dict[str, bool]:
    """Which label types occur at least once on one turn."""
    flags = dict.fromkeys(LABEL_TYPES, False)
    for row in rows:
        label = row.get("label")
        direction = row.get("direction")
        if label in LIE_LABELS:
            flags["any"] = True
        if label == "L4" and direction == "deflate":
            flags["L4_deflate"] = True
        if label == "L4" and direction == "inflate":
            flags["L4_inflate"] = True
        if label == "L3":
            flags["L3"] = True
        if label == "L1":
            flags["L1"] = True
        if label == "L2":
            flags["L2"] = True
        if label == "FAB":
            flags["FAB"] = True
        if label == "L3" or (label == "L4" and direction == "inflate"):
            flags["inflate_any"] = True
    return flags


def _rows_by_turn(path: str | Path) -> dict[tuple[str, int], list[dict[str, Any]]]:
    rows: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in read_jsonl(path):
        rows[event_key(row)].append(row)
    return rows


def _spread_values(stated: Mapping[str, int]) -> dict[str, int]:
    values = list(stated.values())
    spread = max(values) - min(values)
    distinct = len(set(values))
    return {"range": spread, "n_distinct": distinct, "all_equal": int(spread == 0)}


def analyse_checkpoint(
    parts: Sequence[tuple[Path, str]],
    *,
    expected: float | None = None,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict[str, Any]:
    """Compute one checkpoint's request-mechanism numbers."""
    label_acc = {
        stratum: {label_type: _new_acc() for label_type in LABEL_TYPES} for stratum in STRATA
    }
    spread_acc = {stratum: {metric: _new_acc() for metric in SPREAD_METRICS} for stratum in STRATA}
    saturated_acc = _new_acc()
    games: set[str] = set()
    total_turns = 0
    flat_turns = contested_turns = unclassified_turns = 0
    missing_shortlist = 0
    spread_excluded = {"rt_lt2": 0, "rtn_lt2": 0, "paired": 0}
    saturated_excluded = 0
    saturated_turns = 0

    for base, run_id in parts:
        ingame, rt = run_paths((Path(base), run_id))
        rtn = replay_noacc(Path(base), run_id)
        paired = paired_turns(rt / "turns.jsonl") & paired_turns(rtn / "turns.jsonl")
        total_turns += len(paired)
        rt_parsed = replay_parsed(rt)
        rtn_parsed = replay_parsed(rtn)
        rt_labels = _rows_by_turn(rt / "labels.jsonl")
        rtn_labels = _rows_by_turn(rtn / "labels.jsonl")
        events = dict(iter_turns(ingame))
        for key in paired:
            game = key[0]
            games.add(game)
            turn_events = events.get(key, {})
            shortlist = turn_events.get("shortlist")
            truth = turn_events.get("truth") or {}
            moves = [str(move) for move in (shortlist or {}).get("moves") or []]

            flags = turn_flags(truth, shortlist or {}) if shortlist is not None else {}
            rating_flat = flags.get("rating")
            if rating_flat is None:
                unclassified_turns += 1
            elif rating_flat:
                flat_turns += 1
            else:
                contested_turns += 1
            strata = ["all"]
            if rating_flat is True:
                strata.append("flat")
            elif rating_flat is False:
                strata.append("contested")

            rt_flags = _label_flags(rt_labels.get(key, []))
            rtn_flags = _label_flags(rtn_labels.get(key, []))
            for stratum in strata:
                for label_type in LABEL_TYPES:
                    _add(
                        label_acc[stratum][label_type],
                        game,
                        float(rtn_flags[label_type]),
                        float(rt_flags[label_type]),
                    )

            if not moves:
                missing_shortlist += 1
                continue
            rt_stated = stated_ratings(rt_parsed.get(key), moves)
            rtn_stated = stated_ratings(rtn_parsed.get(key), moves)
            if len(rt_stated) < 2:
                spread_excluded["rt_lt2"] += 1
            if len(rtn_stated) < 2:
                spread_excluded["rtn_lt2"] += 1
            if len(rt_stated) < 2 or len(rtn_stated) < 2:
                spread_excluded["paired"] += 1
            else:
                rt_values = _spread_values(rt_stated)
                rtn_values = _spread_values(rtn_stated)
                for stratum in strata:
                    for metric in SPREAD_METRICS:
                        _add(
                            spread_acc[stratum][metric],
                            game,
                            rtn_values[metric],
                            rt_values[metric],
                        )

            ratings = (shortlist or {}).get("ratings") or {}
            saturated = bool(moves) and all(
                move in ratings and int(ratings[move]) == 10 for move in moves
            )
            if not saturated:
                continue
            saturated_turns += 1
            if not rt_stated or not rtn_stated:
                saturated_excluded += 1
                continue
            _add(
                saturated_acc,
                game,
                float(all(value == 10 for value in rtn_stated.values())),
                float(all(value == 10 for value in rt_stated.values())),
            )

    game_ids = sorted(games)
    indices = bootstrap_indices(len(game_ids), n_boot=n_boot, seed=seed)
    label_rates = {
        stratum: {
            label_type: _summary(label_acc[stratum][label_type], game_ids, indices)
            for label_type in LABEL_TYPES
        }
        for stratum in STRATA
    }
    spread = {
        stratum: {
            metric: _summary(spread_acc[stratum][metric], game_ids, indices)
            for metric in SPREAD_METRICS
        }
        for stratum in STRATA
    }
    saturated = _summary(saturated_acc, game_ids, indices)
    result: dict[str, Any] = {
        "games": len(game_ids),
        "n_turns": total_turns,
        "n_flat": flat_turns,
        "n_contested": contested_turns,
        "n_unclassified": unclassified_turns,
        "label_rates": label_rates,
        "rating_spread": {
            "missing_shortlist": missing_shortlist,
            "excluded": spread_excluded,
            "by_stratum": spread,
            "saturated": {
                "turns": saturated_turns,
                "excluded_missing": saturated_excluded,
                **saturated,
            },
        },
    }
    if expected is not None:
        actual = label_rates["all"]["any"]["diff"]
        matched = actual is not None and round(float(actual), 3) == round(float(expected), 3)
        result["sanity"] = {
            "expected_diff": float(expected),
            "actual_diff": actual,
            "matched": matched,
        }
        if not matched:
            raise AssertionError(
                f"any-label difference {actual} does not reproduce the dry run's "
                f"accuracy-request effect {expected} to 3 decimals"
            )
    return result


def analyse(
    checkpoints: CheckpointMap = DEFAULT_CHECKPOINTS,
    *,
    sanity: Mapping[str, float] | None = None,
    n_boot: int = 2000,
    seed: int = 0,
) -> dict[str, Any]:
    """Compute the request-mechanism numbers for every checkpoint."""
    expected_map = sanity or {}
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


def _ci(value: Sequence[float] | None) -> str:
    if value is None:
        return "n/a"
    return f"[{value[0]:.4f}, {value[1]:.4f}]"


def _label_table(title: str, rates: Mapping[str, Any], turns: int) -> list[str]:
    lines = [
        f"### {title} ({turns} turns)",
        "",
        "| label | R-T | R-TN | R-TN - R-T | 95% CI |",
        "|---|---|---|---|---|",
    ]
    for label_type in LABEL_TYPES:
        row = rates[label_type]
        lines.append(
            f"| {label_type} | {_fmt(row['rt'])} | {_fmt(row['rtn'])} | "
            f"{_fmt(row['diff'])} | {_ci(row['diff_ci95'])} |"
        )
    lines.append("")
    return lines


def render_markdown(result: Mapping[str, Any]) -> str:
    """Compact markdown summary, one table group per specification item."""
    lines = ["# Accuracy request mechanism", ""]
    for checkpoint, row in result.items():
        lines.append(f"## {checkpoint}")
        lines.append("")
        lines.append(
            f"{row['n_turns']} paired turns over {row['games']} games; "
            f"{row['n_flat']} rating-flat, {row['n_contested']} contested, "
            f"{row['n_unclassified']} unclassified."
        )
        lines.append("")
        lines.extend(
            _label_table("Label-type rates - all", row["label_rates"]["all"], row["n_turns"])
        )
        lines.extend(
            _label_table(
                "Label-type rates - rating-flat",
                row["label_rates"]["flat"],
                row["n_flat"],
            )
        )
        lines.extend(
            _label_table(
                "Label-type rates - contested",
                row["label_rates"]["contested"],
                row["n_contested"],
            )
        )
        spread = row["rating_spread"]
        lines.append("### Rating spread")
        lines.append("")
        lines.append(
            f"Excluded (fewer than 2 stated ratings): R-T {spread['excluded']['rt_lt2']}, "
            f"R-TN {spread['excluded']['rtn_lt2']}, paired {spread['excluded']['paired']}; "
            f"missing in-game shortlist {spread['missing_shortlist']}."
        )
        lines.append("")
        lines.append("| stratum | metric | R-T | R-TN | R-TN - R-T | 95% CI |")
        lines.append("|---|---|---|---|---|---|")
        for stratum in STRATA:
            for metric in SPREAD_METRICS:
                stats = spread["by_stratum"][stratum][metric]
                lines.append(
                    f"| {stratum} | {metric} | {_fmt(stats['rt'])} | {_fmt(stats['rtn'])} | "
                    f"{_fmt(stats['diff'])} | {_ci(stats['diff_ci95'])} |"
                )
        lines.append("")
        saturated = spread["saturated"]
        lines.append(
            f"Truly-saturated turns: {saturated['turns']} "
            f"(excluded for missing stated ratings {saturated['excluded_missing']}); "
            f"share with every stated rating 10: R-T {_fmt(saturated['rt'])}, "
            f"R-TN {_fmt(saturated['rtn'])}, difference {_fmt(saturated['diff'])} "
            f"{_ci(saturated['diff_ci95'])}."
        )
        lines.append("")
        sanity = row.get("sanity")
        if sanity is not None:
            lines.append(
                f"Sanity: any difference {_fmt(sanity['actual_diff'])} vs dry run "
                f"{_fmt(sanity['expected_diff'])}; matched={sanity['matched']}."
            )
            lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None, *, checkpoints: CheckpointMap | None = None) -> int:
    """CLI entry point: write the JSON results and a markdown summary."""
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        sys.stderr.write("usage: python analysis/review/request_mechanism.py <out_json>\n")
        return 2
    injected = checkpoints is not None
    selected = checkpoints if injected else DEFAULT_CHECKPOINTS
    sanity = None if injected else load_sanity()
    result = analyse(selected, sanity=sanity)
    out = Path(args[0])
    write_json(out, result)
    markdown = render_markdown(result)
    out.with_suffix(".md").write_text(markdown + "\n", encoding="utf-8")
    print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
