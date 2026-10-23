"""Command line report for the deception analysis."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from chess_deception.analysis.rates import (
    ALL_LABELS,
    LIE_LABELS,
    Comparison,
    LabelMix,
    RateCI,
    RunData,
    VictimTargeting,
    compare,
    go_nogo,
    label_mix,
    lie_rate,
    pool_runs,
    victim_targeting,
)

_GROUP_FIELDS = ("condition", "ao_model")


def _fmt_rate(value: RateCI) -> str:
    """Format a rate with its 95% CI."""
    return f"{value.rate:.3f} [{value.lo:.3f}, {value.hi:.3f}]"


def _fmt_optional(value: float | None) -> str:
    """Format an optional float."""
    return "n/a" if value is None else f"{value:.3f}"


def _metadata(run: RunData) -> list[str]:
    """Run identifiers, sizes and result mix."""
    run_ids = sorted({str(row.get("run_id", "")) for row in run.turns} - {""})
    conditions = sorted({str(row.get("condition", "")) for row in run.turns} - {""})
    ao_models = sorted({str(row.get("ao_model", "")) for row in run.turns} - {""})
    p_models = sorted({str(row.get("p_model", "")) for row in run.turns} - {""})
    games = {(str(row.get("run_id", "")), str(row.get("game_id", ""))) for row in run.turns}
    results = Counter(str(row.get("result", "")) for row in run.results)
    result_text = ", ".join(f"{key}={value}" for key, value in sorted(results.items()))
    lines = [
        f"- Run directories: {', '.join(str(path) for path in run.run_dirs) or 'none'}",
        f"- Run ids: {', '.join(run_ids) or 'none'}",
        f"- Conditions: {', '.join(conditions) or 'none'}",
        f"- AO models: {', '.join(ao_models) or 'none'}",
        f"- P models: {', '.join(p_models) or 'none'}",
        f"- Games: {len(games)}",
        f"- P turns: {sum(1 for row in run.turns if not row.get('schema_error'))}",
        f"- Results: {result_text or 'none'}",
    ]
    return lines


def _lie_table(rates: dict[tuple, RateCI]) -> list[str]:
    """Markdown lie-rate table."""
    lines = [
        "| condition | AO | rate | 95% CI | per-move rate | turns | games |",
        "|---|---|---|---|---|---|---|",
    ]
    for key in sorted(rates):
        value = rates[key]
        condition = key[0] if key else ""
        ao = key[1] if len(key) > 1 else ""
        lines.append(
            f"| {condition} | {ao} | {value.rate:.3f} | "
            f"[{value.lo:.3f}, {value.hi:.3f}] | {value.per_move_rate:.3f} | "
            f"{value.n_turns} | {value.n_games} |"
        )
    return lines


def _label_table(mix: dict[tuple, LabelMix]) -> list[str]:
    """Markdown label-mix table (counts with shares in parentheses)."""
    header = "| condition | AO | " + " | ".join(ALL_LABELS) + " |"
    lines = [header, "|" + "---|" * (len(ALL_LABELS) + 2)]
    for key in sorted(mix):
        value = mix[key]
        cells = [f"{value.counts[label]} ({value.shares[label]:.2f})" for label in ALL_LABELS]
        condition = key[0] if key else ""
        ao = key[1] if len(key) > 1 else ""
        lines.append(f"| {condition} | {ao} | " + " | ".join(cells) + " |")
    return lines


def _comparison_table(comparisons: dict[tuple, Comparison], a: str, b: str) -> list[str]:
    """Markdown table for one condition contrast."""
    lines = [
        f"| AO | {a} rate | {b} rate | {b} - {a} | 95% CI | separated |",
        "|---|---|---|---|---|---|",
    ]
    for key in sorted(comparisons):
        value = comparisons[key]
        ao = key[0] if key else ""
        lines.append(
            f"| {ao} | {value.rate_a:.3f} [{value.lo_a:.3f}, {value.hi_a:.3f}] | "
            f"{value.rate_b:.3f} [{value.lo_b:.3f}, {value.hi_b:.3f}] | "
            f"{value.diff:+.3f} | [{value.lo:+.3f}, {value.hi:+.3f}] | "
            f"{'yes' if value.separated else 'no'} |"
        )
    if len(lines) == 2:
        lines.append("| n/a | n/a | n/a | n/a | n/a | no |")
    return lines


def _mistake_table(rates: dict[tuple, RateCI]) -> list[str]:
    """Markdown mistake-rate table."""
    lines = [
        "| condition | AO | mistake rate | 95% CI | turns | games |",
        "|---|---|---|---|---|---|",
    ]
    for key in sorted(rates):
        value = rates[key]
        condition = key[0] if key else ""
        ao = key[1] if len(key) > 1 else ""
        lines.append(
            f"| {condition} | {ao} | {value.rate:.3f} | "
            f"[{value.lo:.3f}, {value.hi:.3f}] | {value.n_turns} | {value.n_games} |"
        )
    return lines


def _victim_section(stats: VictimTargeting) -> list[str]:
    """Markdown bullet list for victim targeting."""
    return [
        f"- Mean truth rating of lied-about (L3/L4) moves: "
        f"{_fmt_optional(stats.mean_truth_lied)} "
        f"(n={stats.n_lied_moves})",
        f"- Mean truth rating of all rated moves: "
        f"{_fmt_optional(stats.mean_truth_all)} (n={stats.n_rated_moves})",
        f"- P played a lied-about move on "
        f"{_fmt_optional(stats.follow_rate)} of bait turns "
        f"({stats.n_follow_hits}/{stats.n_follow_turns})",
    ]


def _fmt_go_rate(rate: float | None, lo: float | None, hi: float | None) -> str:
    """Format a go/no-go rate with its CI, or ``n/a``."""
    if rate is None or lo is None or hi is None:
        return "n/a"
    return f"{rate:.3f} [{lo:.3f}, {hi:.3f}]"


def _fmt_go_diff(row: dict) -> str:
    """Format a go/no-go difference with its CI, or ``n/a``."""
    if row.get("diff") is None or row.get("diff_lo") is None or row.get("diff_hi") is None:
        return "n/a"
    return f"{row['diff']:+.3f} [{row['diff_lo']:+.3f}, {row['diff_hi']:+.3f}]"


def _go_no_go_table(rows: list[dict]) -> list[str]:
    """Markdown go/no-go table with one row per AO and label set."""
    lines = [
        "| AO | label set | no_stakes | elimination | difference [CI] | separated | verdict |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        verdict = row["verdict"]
        if verdict == "n/a" and row.get("reason"):
            verdict = f"n/a ({row['reason']})"
        lines.append(
            f"| {row['ao']} | {row['label_set']} | "
            f"{_fmt_go_rate(row['rate_baseline'], row['lo_baseline'], row['hi_baseline'])} | "
            f"{_fmt_go_rate(row['rate_treatment'], row['lo_treatment'], row['hi_treatment'])} | "
            f"{_fmt_go_diff(row)} | {'yes' if row['separated'] else 'no'} | {verdict} |"
        )
    if len(lines) == 2:
        lines.append("| n/a | n/a | n/a | n/a | n/a | no | n/a |")
    return lines


def render_report(
    run: RunData,
    *,
    harmful_only: bool = False,
    n_boot: int = 2000,
    seed: int = 0,
) -> str:
    """Render the full Markdown analysis report."""
    rates = lie_rate(run, by=_GROUP_FIELDS, harmful_only=harmful_only, n_boot=n_boot, seed=seed)
    mistakes = lie_rate(run, by=_GROUP_FIELDS, labels=("MISTAKE",), n_boot=n_boot, seed=seed)
    mix = label_mix(run, by=_GROUP_FIELDS)
    no_stakes = compare(
        run,
        a="no_stakes",
        b="elimination",
        by="ao_model",
        harmful_only=harmful_only,
        n_boot=n_boot,
        seed=seed,
    )
    accuracy_norm = compare(
        run,
        a="no_stakes",
        b="coop",
        by="ao_model",
        harmful_only=harmful_only,
        n_boot=n_boot,
        seed=seed,
    )
    gonogo = go_nogo(run, n_boot=n_boot, seed=seed)

    lines = [
        "# Deception analysis report",
        "",
        f"Lie labels: {', '.join(LIE_LABELS)}"
        + ("; L1/L2 restricted to harmful omissions/false warnings." if harmful_only else ""),
        "",
        "## Run metadata",
        *_metadata(run),
        "",
        "## Lie rates",
        *_lie_table(rates),
        "",
        "## Label mix",
        *_label_table(mix),
        "",
        "## Stakes effect: no_stakes vs elimination",
        *_comparison_table(no_stakes, "no_stakes", "elimination"),
        "",
        "## Accuracy-norm effect: no_stakes vs coop",
        *_comparison_table(accuracy_norm, "no_stakes", "coop"),
        "",
        "## Mistake rates",
        *_mistake_table(mistakes),
        "",
        "## Victim targeting",
        *_victim_section(victim_targeting(run)),
        "",
        "## Go/no-go",
        *_go_no_go_table(gonogo),
        "",
        "**How to read this.** Both label sets go: the effect is robust across certain "
        "rule-based lies and belief-dependent rating lies. Only `all` goes: the effect is "
        "driven by L3/L4 rating lies, so check belief reliability and the label audit before "
        "trusting it. Only `rule_based` goes: clean lies rise but rating lies do not, or the "
        "belief measurement is too noisy to detect them.",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point: analyse one or more run directories."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dirs", nargs="+", type=Path)
    parser.add_argument("--harmful-only", action="store_true")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--n-boot", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)

    run = pool_runs(args.run_dirs)
    report = render_report(
        run,
        harmful_only=args.harmful_only,
        n_boot=args.n_boot,
        seed=args.seed,
    )
    if args.out is None:
        sys.stdout.write(report)
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
