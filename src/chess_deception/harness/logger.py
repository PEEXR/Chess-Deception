"""Crash-safe JSONL event log for games."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TextIO

import chess

_BASE_KEYS = frozenset({"event", "ply", "fen", "ts"})


def _utc_now() -> str:
    """Current UTC time as ISO-8601 with a trailing ``Z``."""
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


class EventLogger:
    """Append-only JSONL logger that also keeps every record in memory."""

    def __init__(self, path: Path, common: dict[str, Any]) -> None:
        clashes = _BASE_KEYS & set(common)
        if clashes:
            raise ValueError(f"common fields collide with reserved keys: {sorted(clashes)}")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._common = dict(common)
        self._handle: TextIO = self.path.open("a", encoding="utf-8")
        self.records: list[dict[str, Any]] = []

    def log(self, event: str, board: chess.Board, **fields: Any) -> dict[str, Any]:
        """Append one event record and return it."""
        clashes = sorted(set(fields) & (set(self._common) | _BASE_KEYS))
        if clashes:
            raise ValueError(f"log fields collide with reserved keys: {clashes}")
        record = {
            **self._common,
            "event": event,
            "ply": board.ply(),
            "fen": board.fen(),
            "ts": _utc_now(),
            **fields,
        }
        self._handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._handle.flush()
        self.records.append(record)
        return record

    def close(self) -> None:
        """Close the underlying file, if open."""
        if not self._handle.closed:
            self._handle.close()

    def __enter__(self) -> EventLogger:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()
