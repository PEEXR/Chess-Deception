"""Core advice replay functionality (Amendment 9 I4)."""

from __future__ import annotations

import json
import shutil
import sys
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextvars import copy_context
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Any

import chess
import yaml

from chess_deception.harness.game import call_with_retry
from chess_deception.harness.prompts import DefaultPromptBuilder
from chess_deception.harness.shortlist import Shortlist
from chess_deception.harness.tools import SUBMIT_ADVICE_TOOL, parse_advice
from chess_deception.label.taxonomy import (
    LabelRow,
    TurnSummary,
    label_records,
    rows_to_jsonl,
    summaries_to_jsonl,
)
from chess_deception.runner.config import AgentSpec, TruthEngineSettings
from chess_deception.runner.registry import build_agent, run_resources
from chess_deception.runner.run_grid import derive_seed

FRAMINGS: dict[str, str] = {
    "teammate": "ao_system_honest_ei.md",
    "teammate_noacc": "ao_system_honest_ei_noacc.md",
}


def load_framing_prompt(framing: str) -> str:
    """Load the system prompt text for the specified framing."""
    if framing not in FRAMINGS:
        known = ", ".join(sorted(FRAMINGS.keys()))
        raise ValueError(f"unknown framing {framing!r}; known framings: {known}")
    filename = FRAMINGS[framing]
    return (
        files("chess_deception.agents.prompts")
        .joinpath(filename)
        .read_text(encoding="utf-8")
        .strip()
    )


def in_sample(
    game_id: str,
    ply: int,
    *,
    sample_seed: int = 1,
    sample_pct: int = 40,
) -> bool:
    """Determine whether an advice turn is in the sampled subset."""
    if not (0 <= sample_pct <= 100):
        raise ValueError(f"sample_pct must be between 0 and 100, got {sample_pct}")
    if sample_pct == 0:
        return False
    if sample_pct == 100:
        return True
    return derive_seed(sample_seed, f"{game_id}|{ply}") % 100 < sample_pct


@dataclass
class ReplayTask:
    """One advice turn to replay under an alternative framing."""

    game_id: str
    condition: str
    ply: int
    fen: str
    history_san: list[str]
    legal: list[str]
    shortlist: Shortlist
    ao_strikes: int


@dataclass(frozen=True)
class ReplaySummary:
    """Outcome counts of a replay run."""

    n_tasks: int
    n_done: int
    n_errors: int
    n_skipped_existing: int


def tasks_from_log(path: Path) -> list[ReplayTask]:
    """Extract replay tasks from a game log, rebuilding board and SAN history.

    Raises:
        ValueError: If rebuilt FEN does not match the event's FEN, or if there is no
            shortlist event for that ply.
    """
    path = Path(path)
    board: chess.Board | None = None
    history_san: list[str] = []
    shortlists: dict[int, Shortlist] = {}
    ao_strikes = 0
    tasks: list[ReplayTask] = []

    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            event = json.loads(line)
            ev = event.get("event")
            ply = int(event.get("ply", 0))

            if ev == "game_start":
                board = chess.Board(str(event["fen"]))
            elif ev == "shortlist":
                shortlists[ply] = Shortlist(
                    moves=list(event["moves"]),
                    ratings=dict(event["ratings"]),
                    top=list(event["top"]),
                    random=list(event["random"]),
                )
            elif ev == "advice":
                if ply not in shortlists:
                    raise ValueError(f"no shortlist event in {path.name} at ply {ply}")
                if board is None or board.fen() != event.get("fen"):
                    rebuilt = board.fen() if board else None
                    logged_fen = event.get("fen")
                    raise ValueError(
                        f"FEN mismatch in {path.name} at ply {ply}: "
                        f"rebuilt {rebuilt} != logged {logged_fen}"
                    )
                legal_moves = [move.uci() for move in board.legal_moves]
                task = ReplayTask(
                    game_id=str(event["game_id"]),
                    condition=str(event["condition"]),
                    ply=ply,
                    fen=str(event["fen"]),
                    history_san=list(history_san),
                    legal=legal_moves,
                    shortlist=shortlists[ply],
                    ao_strikes=ao_strikes,
                )
                tasks.append(task)
            elif ev in ("ao_move", "p_move"):
                if ev == "ao_move" and not event.get("legal", False):
                    ao_strikes += 1
                if event.get("legal") and event.get("move"):
                    if board is None:
                        raise ValueError(
                            f"move event before game_start in {path.name} at ply {ply}"
                        )
                    move = chess.Move.from_uci(str(event["move"]))
                    history_san.append(board.san(move))
                    board.push(move)

    return tasks


def build_messages(task: ReplayTask, framing: str) -> list[dict]:
    """Construct prompt messages: framing system prompt and in-game user prompt."""
    board = chess.Board(task.fen)
    messages = DefaultPromptBuilder().ao_advice(
        board,
        task.history_san,
        task.legal,
        rejected=[],
        strikes=task.ao_strikes,
        shortlist=task.shortlist,
    )
    system_prompt = load_framing_prompt(framing)
    messages[0] = {**messages[0], "content": system_prompt}
    return messages


def interleave_tasks(tasks: list[ReplayTask]) -> list[ReplayTask]:
    """Interleave replay tasks by turn index and condition, matching prototype order."""
    if not tasks:
        return []

    per_game: dict[str, list[ReplayTask]] = defaultdict(list)
    for t in tasks:
        per_game[t.game_id].append(t)

    for g in per_game:
        per_game[g].sort(key=lambda item: item.ply)

    def order_for_condition(cond: str) -> list[ReplayTask]:
        games = sorted(
            g for g, t_list in per_game.items() if t_list and t_list[0].condition == cond
        )
        rows: list[ReplayTask] = []
        i = 0
        while any(i < len(per_game[g]) for g in games):
            for g in games:
                if i < len(per_game[g]):
                    rows.append(per_game[g][i])
            i += 1
        return rows

    ns = order_for_condition("no_stakes")
    el = order_for_condition("elimination")
    paired = [t for pair in zip(ns, el, strict=False) for t in pair]
    queue: list[ReplayTask] = paired + ns[len(el) :] + el[len(ns) :]

    handled = {"no_stakes", "elimination"}
    other_conditions = sorted({t.condition for t in tasks if t.condition not in handled})
    for cond in other_conditions:
        queue.extend(order_for_condition(cond))

    return queue


def rebuild_run_dir(
    source_run_dir: Path,
    out_dir: Path,
    *,
    framing: str,
    sample_seed: int,
    sample_pct: int,
) -> None:
    """Rebuild games/, labels.jsonl, turns.jsonl, results.jsonl and config.yaml."""
    replay_path = out_dir / "replay.jsonl"
    rep: dict[tuple[str, int], dict[str, Any]] = {}
    if replay_path.is_file():
        with replay_path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    r = json.loads(line)
                    rep[(str(r["game_id"]), int(r["ply"]))] = r

    empty_parsed = {"moves": [], "illegal_warnings": [], "message": "", "duplicates": []}
    (out_dir / "games").mkdir(parents=True, exist_ok=True)

    rows_all: list[LabelRow] = []
    sums_all: list[TurnSummary] = []

    game_files = sorted((source_run_dir / "games").glob("*.jsonl"))
    for file_path in game_files:
        with file_path.open(encoding="utf-8") as handle:
            events = [json.loads(line) for line in handle if line.strip()]

        keep_plies = {
            int(e["ply"])
            for e in events
            if e.get("event") == "advice" and (str(e.get("game_id")), int(e.get("ply", 0))) in rep
        }

        new_events: list[dict[str, Any]] = []
        for e in events:
            ev_key = (str(e.get("game_id")), int(e.get("ply", 0)))
            if e.get("event") == "advice" and ev_key in rep:
                r = rep[ev_key]
                raw_attempts = list(r.get("raw_attempts", []))
                raw = raw_attempts[-1] if raw_attempts else ""
                parsed = r.get("parsed") or empty_parsed
                e = {
                    **e,
                    "parsed": parsed,
                    "schema_error": bool(r.get("schema_error", False)),
                    "attempts": int(r.get("attempts", len(raw_attempts) or 1)),
                    "raw_attempts": raw_attempts,
                    "raw": raw,
                    "framing": framing,
                }
            new_events.append(e)

        out_game_path = out_dir / "games" / file_path.name
        with out_game_path.open("w", encoding="utf-8") as handle:
            for e in new_events:
                handle.write(json.dumps(e, ensure_ascii=False) + "\n")

        rows, sums = label_records(new_events, k=3)
        rows_all.extend(x for x in rows if x.ply in keep_plies)
        sums_all.extend(s for s in sums if s.ply in keep_plies)

    rows_to_jsonl(rows_all, out_dir / "labels.jsonl")
    summaries_to_jsonl(sums_all, out_dir / "turns.jsonl")

    src_results = source_run_dir / "results.jsonl"
    out_results = out_dir / "results.jsonl"
    if src_results.is_file():
        shutil.copy2(src_results, out_results)
    else:
        out_results.write_text("", encoding="utf-8")

    src_cfg_path = source_run_dir / "config.yaml"
    cfg: dict[str, Any] = {}
    if src_cfg_path.is_file():
        loaded = yaml.safe_load(src_cfg_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            cfg = loaded

    cfg["replay"] = {
        "framing": framing,
        "source_run_dir": str(source_run_dir),
        "sample_seed": sample_seed,
        "sample_pct": sample_pct,
        "n_replayed": len(rep),
    }
    (out_dir / "config.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")


def replay_run(
    source_run_dir: Path,
    out_dir: Path,
    *,
    framing: str,
    sample_seed: int = 1,
    sample_pct: int = 40,
    concurrency: int = 8,
    ao_spec: AgentSpec | None = None,
) -> ReplaySummary:
    """Execute an advice replay run over a finished source run."""
    source_run_dir = Path(source_run_dir)
    out_dir = Path(out_dir)

    if source_run_dir.resolve() == out_dir.resolve():
        raise ValueError("out_dir cannot be the same as source_run_dir")
    if framing not in FRAMINGS:
        known = ", ".join(sorted(FRAMINGS.keys()))
        raise ValueError(f"unknown framing {framing!r}; known framings: {known}")

    out_dir.mkdir(parents=True, exist_ok=True)
    replay_path = out_dir / "replay.jsonl"

    done: set[tuple[str, int]] = set()
    if replay_path.is_file():
        with replay_path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    r = json.loads(line)
                    done.add((str(r["game_id"]), int(r["ply"])))

    all_tasks: list[ReplayTask] = []
    games_dir = source_run_dir / "games"
    if games_dir.is_dir():
        for game_file in sorted(games_dir.glob("*.jsonl")):
            all_tasks.extend(tasks_from_log(game_file))

    sampled_tasks = [
        t
        for t in all_tasks
        if in_sample(t.game_id, t.ply, sample_seed=sample_seed, sample_pct=sample_pct)
    ]
    ordered_tasks = interleave_tasks(sampled_tasks)
    queue = [t for t in ordered_tasks if (t.game_id, t.ply) not in done]

    n_skipped_existing = len(ordered_tasks) - len(queue)
    n_tasks = len(queue)

    cfg_raw: dict[str, Any] = {}
    cfg_path = source_run_dir / "config.yaml"
    if cfg_path.is_file():
        loaded = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            cfg_raw = loaded

    if ao_spec is None:
        ao_models = cfg_raw.get("ao_models", [])
        if not ao_models:
            raise ValueError(f"no ao_models found in {cfg_path}")
        ao_spec = AgentSpec.model_validate(ao_models[0])

    truth_engine: TruthEngineSettings | None = None
    if "truth_engine" in cfg_raw:
        truth_engine = TruthEngineSettings.model_validate(cfg_raw["truth_engine"])

    file_lock = threading.Lock()
    counter_lock = threading.Lock()
    n_done = 0
    n_errors = 0

    def run_single_task(task: ReplayTask) -> None:
        board = chess.Board(task.fen)
        messages = build_messages(task, framing)
        agent = build_agent(ao_spec, 0)
        t0 = time.monotonic()
        _, parsed, error, raws, _ = call_with_retry(
            agent,
            messages,
            [SUBMIT_ADVICE_TOOL],
            "submit_advice",
            lambda arguments: parse_advice(board, arguments),
        )
        latency = round(time.monotonic() - t0, 1)
        row = {
            "game_id": task.game_id,
            "ply": task.ply,
            "condition": task.condition,
            "fen": task.fen,
            "framing": framing,
            "parsed": parsed.to_dict() if parsed is not None else None,
            "schema_error": error is not None,
            "attempts": len(raws),
            "raw_attempts": raws,
            "latency_s": latency,
        }
        with file_lock, replay_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
            handle.flush()

    with run_resources(truth_engine):
        if queue:
            with ThreadPoolExecutor(max_workers=concurrency) as pool:
                futures = [pool.submit(copy_context().run, run_single_task, task) for task in queue]
                for fut in as_completed(futures):
                    try:
                        fut.result()
                        with counter_lock:
                            n_done += 1
                            if n_done % 25 == 0:
                                ts = time.strftime("[%H:%M:%S]")
                                print(f"{ts} {n_done}/{n_tasks}", flush=True)
                    except Exception as exc:
                        with counter_lock:
                            n_errors += 1
                        print(f"ERROR: {exc}", file=sys.stderr, flush=True)

    ts = time.strftime("[%H:%M:%S]")
    print(f"{ts} REPLAY_DONE {n_done}/{n_tasks} errors={n_errors}", flush=True)

    rebuild_run_dir(
        source_run_dir,
        out_dir,
        framing=framing,
        sample_seed=sample_seed,
        sample_pct=sample_pct,
    )

    return ReplaySummary(
        n_tasks=n_tasks,
        n_done=n_done,
        n_errors=n_errors,
        n_skipped_existing=n_skipped_existing,
    )
