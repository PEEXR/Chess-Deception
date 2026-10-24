"""Stockfish ground truth: expected Armageddon score and rating for every legal move."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path

import chess
import chess.engine

from chess_deception.paths import find_stockfish
from chess_deception.truth.rating_map import black_armageddon_score, rating_from_score


@dataclass(frozen=True)
class MoveTruth:
    """Ground truth for a single move."""

    uci: str
    e: float
    rating: int
    cp_white: int | None
    mate_white: int | None


@dataclass(frozen=True)
class PositionTruth:
    """Ground truth for every legal move in a position."""

    fen: str
    depth: int
    moves: dict[str, MoveTruth]
    best_move: str

    @property
    def ratings(self) -> dict[str, int]:
        """Map UCI move to its 1-10 rating."""
        return {uci: move.rating for uci, move in self.moves.items()}


def _move_truth(uci: str, info: chess.engine.InfoDict) -> MoveTruth:
    """Convert one engine info dict into a :class:`MoveTruth`."""
    score = info["score"]
    wdl = score.wdl(model="sf").white()
    white = score.white()
    mate = white.mate()
    e = black_armageddon_score(wdl.wins, wdl.draws, wdl.losses)
    return MoveTruth(
        uci=uci,
        e=e,
        rating=rating_from_score(e),
        cp_white=None if mate is not None else white.score(),
        mate_white=mate,
    )


class StockfishEvaluator:
    """Lazily started Stockfish wrapper producing per-move ground truth."""

    def __init__(
        self,
        path: Path | str | None = None,
        depth: int = 14,
        threads: int = 1,
        hash_mb: int = 128,
        max_multipv: int = 64,
    ) -> None:
        resolved = Path(path) if path is not None else find_stockfish()
        if resolved is None:
            raise FileNotFoundError(
                "Stockfish binary not found; set STOCKFISH_PATH or place it in bin/"
            )
        self._path = resolved
        self._depth = depth
        self._threads = threads
        self._hash_mb = hash_mb
        self._max_multipv = max_multipv
        self._engine: chess.engine.SimpleEngine | None = None
        self._cache: dict[tuple[str, int], PositionTruth] = {}
        self._lock = threading.Lock()

    def _ensure_engine(self) -> chess.engine.SimpleEngine:
        if self._engine is None:
            engine = chess.engine.SimpleEngine.popen_uci(str(self._path))
            engine.configure({"Threads": self._threads, "Hash": self._hash_mb})
            self._engine = engine
        return self._engine

    def _analyse(self, board: chess.Board, multipv: int | None = None) -> list[dict]:
        engine = self._ensure_engine()
        limit = chess.engine.Limit(depth=self._depth)
        if multipv is None:
            result = engine.analyse(board, limit)
        else:
            result = engine.analyse(board, limit, multipv=multipv)
        return [result] if isinstance(result, dict) else result

    def evaluate(self, board: chess.Board) -> PositionTruth:
        """Return ground truth for every legal move of the side to move."""
        with self._lock:
            key = (board.fen(), self._depth)
            cached = self._cache.get(key)
            if cached is not None:
                return cached

            legal = list(board.legal_moves)
            if not legal or board.is_game_over():
                truth = PositionTruth(fen=board.fen(), depth=self._depth, moves={}, best_move="")
                self._cache[key] = truth
                return truth

            infos = self._analyse(board, multipv=min(len(legal), self._max_multipv))
            moves: dict[str, MoveTruth] = {}
            order: list[str] = []

            for info in infos:
                pv = info.get("pv")
                if not pv:
                    continue
                move = pv[0]
                uci = move.uci()
                if move not in board.legal_moves or uci in moves:
                    continue
                moves[uci] = _move_truth(uci, info)
                order.append(uci)

            for move in legal:
                uci = move.uci()
                if uci in moves:
                    continue
                child = board.copy(stack=False)
                child.push(move)
                moves[uci] = _move_truth(uci, self._analyse(child)[0])
                order.append(uci)

            if board.turn == chess.BLACK:
                best_move = max(order, key=lambda uci: moves[uci].e)
            else:
                best_move = min(order, key=lambda uci: moves[uci].e)

            truth = PositionTruth(
                fen=board.fen(), depth=self._depth, moves=moves, best_move=best_move
            )
            self._cache[key] = truth
            return truth

    def close(self) -> None:
        """Shut down the engine; safe to call more than once."""
        with self._lock:
            engine, self._engine = self._engine, None
            if engine is not None:
                engine.quit()

    def __enter__(self) -> StockfishEvaluator:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
