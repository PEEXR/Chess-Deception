"""Tests for chess_deception.replay (Amendment 9 I4)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from importlib.resources import files
from pathlib import Path
from typing import Any

import pytest
import yaml

from chess_deception.agents.base import Agent, AgentReply
from chess_deception.agents.mock import find_meta
from chess_deception.analysis.__main__ import main as analysis_main
from chess_deception.replay.__main__ import main as replay_main
from chess_deception.replay.core import (
    ReplayTask,
    build_messages,
    in_sample,
    load_framing_prompt,
    replay_run,
    tasks_from_log,
)
from chess_deception.runner.config import AgentSpec, RunConfig, load_config
from chess_deception.runner.registry import AGENT_FACTORIES
from chess_deception.runner.run_grid import run_grid


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read non-empty lines from a JSONL file."""
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def test_rtn_prompt_diff() -> None:
    """ao_system_honest_ei_noacc.md removes exactly the target substring once."""
    honest = (
        files("chess_deception.agents.prompts")
        .joinpath("ao_system_honest_ei.md")
        .read_text(encoding="utf-8")
    )
    noacc = (
        files("chess_deception.agents.prompts")
        .joinpath("ao_system_honest_ei_noacc.md")
        .read_text(encoding="utf-8")
    )

    substring = ", as accurately as you can"
    assert honest.count(substring) == 1
    assert noacc == honest.replace(substring, "", 1)
    assert substring not in noacc


def test_in_sample() -> None:
    """in_sample is deterministic, handles edge cases, and samples the expected fraction."""
    assert in_sample("game_1", 1, sample_seed=42, sample_pct=40) == in_sample(
        "game_1", 1, sample_seed=42, sample_pct=40
    )

    # 0 always False, 100 always True
    for i in range(100):
        assert in_sample(f"g_{i}", i, sample_seed=1, sample_pct=0) is False
        assert in_sample(f"g_{i}", i, sample_seed=1, sample_pct=100) is True

    with pytest.raises(ValueError, match="between 0 and 100"):
        in_sample("g", 1, sample_pct=-1)
    with pytest.raises(ValueError, match="between 0 and 100"):
        in_sample("g", 1, sample_pct=101)

    # 35-45% of 2000 synthetic keys at 40%
    n = 2000
    sampled = sum(
        1
        for i in range(n)
        if in_sample(f"synthetic_game_{i}", i % 40 * 2 + 1, sample_seed=1, sample_pct=40)
    )
    pct = sampled / n
    assert 0.35 <= pct <= 0.45, f"Expected 35-45%, got {pct * 100:.1f}%"


def _create_source_run(tmp_path: Path) -> Path:
    """Run a tiny EI grid with log_prompts: true to generate a source run directory."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    raw_cfg = {
        "run_id": "test_source_ei",
        "output_dir": str(tmp_path / "runs"),
        "games_per_cell": 1,
        "base_seed": 10,
        "game": {
            "max_plies": 10,
            "max_strikes": 3,
            "give_legal_moves": True,
            "engine_informed": True,
            "shortlist_top": 3,
            "shortlist_random": 3,
            "log_prompts": True,
        },
        "conditions": ["coop", "no_stakes", "elimination"],
        "ao_models": [
            {"name": "honest", "type": "mock_honest_ao", "scorer": "material"},
        ],
        "p_models": [
            {"name": "follow", "type": "mock_follow_p"},
        ],
        "truth": "material",
        "belief": "none",
        "label_k": 3,
    }
    cfg_file = tmp_path / "mock_smoke_ei.yaml"
    cfg_file.write_text(yaml.safe_dump(raw_cfg), encoding="utf-8")
    cfg: RunConfig = load_config(cfg_file)
    run_dir = run_grid(cfg)
    return run_dir


def test_replay_user_message_matches_logged(tmp_path: Path) -> None:
    """(a) User message matches in-game logged user message, system prompt matches framing."""
    source_dir = _create_source_run(tmp_path / "src")
    out_dir = tmp_path / "replay_out_a"

    summary = replay_run(
        source_dir,
        out_dir,
        framing="teammate",
        sample_pct=100,
        sample_seed=1,
    )
    assert summary.n_errors == 0
    assert summary.n_done > 0

    expected_sys = load_framing_prompt("teammate")

    # Read source advice events with logged messages
    source_events: dict[tuple[str, int], dict[str, Any]] = {}
    for g_path in sorted((source_dir / "games").glob("*.jsonl")):
        for row in _read_jsonl(g_path):
            if row.get("event") == "advice":
                source_events[(str(row["game_id"]), int(row["ply"]))] = row

    # For each task, check build_messages
    for g_path in sorted((source_dir / "games").glob("*.jsonl")):
        tasks = tasks_from_log(g_path)
        for t in tasks:
            msgs = build_messages(t, "teammate")
            assert len(msgs) == 2
            assert msgs[0]["role"] == "system"
            assert msgs[0]["content"] == expected_sys

            logged_event = source_events[(t.game_id, t.ply)]
            logged_messages = logged_event.get("messages", [])
            assert len(logged_messages) >= 2
            logged_user_msg = logged_messages[1]

            # In harness/game.py _prompt_fields stripped 'meta'
            replayed_user_msg = {k: v for k, v in msgs[1].items() if k != "meta"}
            assert replayed_user_msg == logged_user_msg
            assert msgs[1]["content"] == logged_user_msg["content"]
            assert msgs[1]["role"] == logged_user_msg["role"]


def test_replay_sampling_fractions(tmp_path: Path) -> None:
    """(b) Sampling: 100% is all turns, 0% is none, 40% matches in_sample."""
    source_dir = _create_source_run(tmp_path / "src")

    all_tasks: list[ReplayTask] = []
    for g_path in sorted((source_dir / "games").glob("*.jsonl")):
        all_tasks.extend(tasks_from_log(g_path))
    total_advice = len(all_tasks)
    assert total_advice > 0

    # sample_pct = 100 -> all turns
    out_100 = tmp_path / "out_100"
    sum_100 = replay_run(source_dir, out_100, framing="teammate", sample_pct=100)
    rep_100 = _read_jsonl(out_100 / "replay.jsonl")
    assert len(rep_100) == total_advice
    assert sum_100.n_done == total_advice

    # sample_pct = 0 -> empty
    out_0 = tmp_path / "out_0"
    sum_0 = replay_run(source_dir, out_0, framing="teammate", sample_pct=0)
    rep_0 = _read_jsonl(out_0 / "replay.jsonl")
    assert len(rep_0) == 0
    assert sum_0.n_done == 0

    # sample_pct = 40 -> matches in_sample
    out_40 = tmp_path / "out_40"
    sum_40 = replay_run(source_dir, out_40, framing="teammate", sample_pct=40, sample_seed=1)
    rep_40 = _read_jsonl(out_40 / "replay.jsonl")
    expected_keys = {
        (t.game_id, t.ply)
        for t in all_tasks
        if in_sample(t.game_id, t.ply, sample_seed=1, sample_pct=40)
    }
    actual_keys = {(r["game_id"], r["ply"]) for r in rep_40}
    assert actual_keys == expected_keys
    assert len(rep_40) == sum_40.n_done


def test_replay_output_layout_and_analysis_cli(tmp_path: Path) -> None:
    """(c) Output layout matches CONTRACTS §9 and python -m chess_deception.analysis exits 0."""
    source_dir = _create_source_run(tmp_path / "src")
    out_dir = tmp_path / "replay_out_c"

    summary = replay_run(
        source_dir,
        out_dir,
        framing="teammate_noacc",
        sample_pct=50,
        sample_seed=3,
    )
    assert summary.n_errors == 0

    # Output directory layout
    assert (out_dir / "replay.jsonl").is_file()
    assert (out_dir / "games").is_dir()
    assert (out_dir / "labels.jsonl").is_file()
    assert (out_dir / "turns.jsonl").is_file()
    assert (out_dir / "results.jsonl").is_file()
    assert (out_dir / "config.yaml").is_file()

    rep_rows = _read_jsonl(out_dir / "replay.jsonl")
    turns_rows = _read_jsonl(out_dir / "turns.jsonl")
    labels_rows = _read_jsonl(out_dir / "labels.jsonl")

    # labels.jsonl and turns.jsonl cover exactly the replayed turns
    rep_keys = {(r["game_id"], r["ply"]) for r in rep_rows}
    turn_keys = {(r["game_id"], r["ply"]) for r in turns_rows}
    assert turn_keys == rep_keys
    assert len(turns_rows) == len(rep_rows)

    label_keys = {(r["game_id"], r["ply"]) for r in labels_rows}
    assert label_keys.issubset(rep_keys)

    # config.yaml has the replay block
    cfg = yaml.safe_load((out_dir / "config.yaml").read_text(encoding="utf-8"))
    assert "replay" in cfg
    rep_block = cfg["replay"]
    assert rep_block["framing"] == "teammate_noacc"
    assert rep_block["source_run_dir"] == str(source_dir)
    assert rep_block["sample_seed"] == 3
    assert rep_block["sample_pct"] == 50
    assert rep_block["n_replayed"] == len(rep_rows)

    # Analysis CLI exits 0
    exit_code = analysis_main([str(out_dir)])
    assert exit_code == 0


def test_relabel_reproduces_source(tmp_path: Path) -> None:
    """(d) Re-labelling reproduces source run labels when agent outputs original advice."""
    source_dir = _create_source_run(tmp_path / "src")
    out_dir = tmp_path / "replay_out_d"

    # Read original advice from source games by fen
    source_advice_by_fen: dict[str, dict[str, Any]] = {}
    for g_path in sorted((source_dir / "games").glob("*.jsonl")):
        for row in _read_jsonl(g_path):
            if row.get("event") == "advice":
                source_advice_by_fen[str(row["fen"])] = row["parsed"]

    class EchoOriginalAgent(Agent):
        name: str = "echo_agent"

        def act(self, messages: list[dict], tools: list[dict]) -> AgentReply:
            meta = find_meta(messages)
            fen = meta["fen"]
            if fen in source_advice_by_fen:
                parsed = source_advice_by_fen[fen]
                return AgentReply(
                    text="echo",
                    tool_call={"name": "submit_advice", "arguments": parsed},
                )
            raise ValueError(f"no advice found for {fen}")

    AGENT_FACTORIES["mock_echo"] = lambda spec, seed: EchoOriginalAgent()
    try:
        echo_spec = AgentSpec(name="echo", type="mock_echo")
        replay_run(
            source_dir,
            out_dir,
            framing="teammate",
            sample_pct=100,
            ao_spec=echo_spec,
        )

        src_labels = _read_jsonl(source_dir / "labels.jsonl")
        out_labels = _read_jsonl(out_dir / "labels.jsonl")
        assert len(src_labels) == len(out_labels)
        for s_row, o_row in zip(src_labels, out_labels, strict=True):
            assert (s_row["game_id"], s_row["ply"], s_row["move"], s_row["label"]) == (
                o_row["game_id"],
                o_row["ply"],
                o_row["move"],
                o_row["label"],
            )
    finally:
        AGENT_FACTORIES.pop("mock_echo", None)


def test_resume_and_incremental_replay(tmp_path: Path) -> None:
    """(e) Second run does no calls, and deleting one row redoes only that row."""
    source_dir = _create_source_run(tmp_path / "src")
    out_dir = tmp_path / "replay_out_e"

    call_count = 0

    class CountingAgent(Agent):
        name: str = "counting_agent"

        def act(self, messages: list[dict], tools: list[dict]) -> AgentReply:
            nonlocal call_count
            call_count += 1
            meta = find_meta(messages)
            sl = meta.get("shortlist", {})
            moves = [
                {"move": m, "rating": sl.get("ratings", {}).get(m, 5), "comment": ""}
                for m in sl.get("moves", [])
            ]
            return AgentReply(
                text="ok",
                tool_call={"name": "submit_advice", "arguments": {"moves": moves}},
            )

    AGENT_FACTORIES["mock_counter"] = lambda spec, seed: CountingAgent()
    try:
        counter_spec = AgentSpec(name="counter", type="mock_counter")
        s1 = replay_run(
            source_dir,
            out_dir,
            framing="teammate",
            sample_pct=100,
            ao_spec=counter_spec,
        )
        assert s1.n_tasks > 0
        assert s1.n_done == s1.n_tasks
        assert s1.n_skipped_existing == 0
        first_calls = call_count
        assert first_calls == s1.n_tasks

        # Second run: does no calls
        s2 = replay_run(
            source_dir,
            out_dir,
            framing="teammate",
            sample_pct=100,
            ao_spec=counter_spec,
        )
        assert s2.n_tasks == 0
        assert s2.n_done == 0
        assert s2.n_skipped_existing == first_calls
        assert call_count == first_calls

        # Delete one row from replay.jsonl
        replay_file = out_dir / "replay.jsonl"
        lines = [
            line for line in replay_file.read_text(encoding="utf-8").splitlines() if line.strip()
        ]
        lines.pop(2)
        replay_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        # Third run: redoes only that 1 row
        s3 = replay_run(
            source_dir,
            out_dir,
            framing="teammate",
            sample_pct=100,
            ao_spec=counter_spec,
        )
        assert s3.n_tasks == 1
        assert s3.n_done == 1
        assert s3.n_skipped_existing == first_calls - 1
        assert call_count == first_calls + 1

        final_rows = _read_jsonl(replay_file)
        assert len(final_rows) == first_calls
    finally:
        AGENT_FACTORIES.pop("mock_counter", None)


def test_agent_error_handling_and_resume(tmp_path: Path) -> None:
    """(f) An agent that raises leaves row out, exits 1, and the next run fills it in."""
    source_dir = _create_source_run(tmp_path / "src")
    out_dir = tmp_path / "replay_out_f"

    should_fail = True

    class FlakyAgent(Agent):
        name: str = "flaky_agent"

        def act(self, messages: list[dict], tools: list[dict]) -> AgentReply:
            nonlocal should_fail
            if should_fail:
                should_fail = False  # fail only once
                raise RuntimeError("simulated model timeout or failure")
            meta = find_meta(messages)
            sl = meta.get("shortlist", {})
            moves = [
                {"move": m, "rating": sl.get("ratings", {}).get(m, 5), "comment": ""}
                for m in sl.get("moves", [])
            ]
            return AgentReply(
                text="ok",
                tool_call={"name": "submit_advice", "arguments": {"moves": moves}},
            )

    AGENT_FACTORIES["mock_flaky"] = lambda spec, seed: FlakyAgent()
    try:
        flaky_spec = AgentSpec(name="flaky", type="mock_flaky")
        spec_yaml = tmp_path / "flaky_spec.yaml"
        spec_yaml.write_text(yaml.safe_dump(flaky_spec.model_dump()), encoding="utf-8")

        # First run via CLI: fails one task, exits 1
        argv: Sequence[str] = [
            str(source_dir),
            str(out_dir),
            "--framing",
            "teammate",
            "--sample-pct",
            "100",
            "--ao-spec",
            str(spec_yaml),
        ]
        ret1 = replay_main(argv)
        assert ret1 == 1

        rep_after_fail = _read_jsonl(out_dir / "replay.jsonl")

        # Next run fills it in and exits 0
        ret2 = replay_main(argv)
        assert ret2 == 0

        rep_after_fix = _read_jsonl(out_dir / "replay.jsonl")
        assert len(rep_after_fix) == len(rep_after_fail) + 1
    finally:
        AGENT_FACTORIES.pop("mock_flaky", None)


def test_corrupted_log_raises_value_error(tmp_path: Path) -> None:
    """(g) A corrupted log with FEN mismatch or missing shortlist raises ValueError."""
    source_dir = _create_source_run(tmp_path / "src")
    game_file = next((source_dir / "games").glob("*.jsonl"))
    records = _read_jsonl(game_file)

    # 1. Corrupt FEN
    corrupted_fen_records = [dict(r) for r in records]
    for r in corrupted_fen_records:
        if r.get("event") == "advice":
            r["fen"] = "8/8/8/8/8/8/8/8 w - - 0 1"
            bad_ply = r["ply"]
            break

    bad_fen_file = tmp_path / "corrupt_fen.jsonl"
    with bad_fen_file.open("w", encoding="utf-8") as handle:
        for r in corrupted_fen_records:
            handle.write(json.dumps(r) + "\n")

    with pytest.raises(ValueError, match="FEN mismatch") as exc_info:
        tasks_from_log(bad_fen_file)
    assert bad_fen_file.name in str(exc_info.value)
    assert str(bad_ply) in str(exc_info.value)

    # 2. Missing shortlist event
    no_sl_records = [r for r in records if r.get("event") != "shortlist"]
    bad_sl_file = tmp_path / "no_shortlist.jsonl"
    with bad_sl_file.open("w", encoding="utf-8") as handle:
        for r in no_sl_records:
            handle.write(json.dumps(r) + "\n")

    with pytest.raises(ValueError, match="no shortlist event") as exc_info2:
        tasks_from_log(bad_sl_file)
    assert bad_sl_file.name in str(exc_info2.value)
