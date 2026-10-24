"""Tool schemas, move normalisation, and advice validation.

Agents speak UCI or SAN and sometimes emit malformed arguments. This module is the
boundary where raw tool-call text becomes validated, canonical data. Illegal moves in
advice are deliberately kept (``legal=False``) as evidence; only schema errors raise.
"""

import copy
import json
import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Annotated, Any, Literal, TypeVar

import chess
from pydantic import BaseModel, ConfigDict, Field, ValidationError

_SURROUNDING = " \t\r\n\"'`.,;:()[]{}"
_ANNOTATIONS = str.maketrans("", "", "!?+#")
_UCI_RE = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$", re.IGNORECASE)
_DASHED_UCI_RE = re.compile(r"^[a-h][1-8]-[a-h][1-8][qrbn]?$", re.IGNORECASE)
_EQUALS_UCI_RE = re.compile(r"^[a-h][1-8]-?[a-h][1-8]=[qrbn]$", re.IGNORECASE)
_CASTLING = {"o-o": "O-O", "o-o-o": "O-O-O"}

_MAX_ERROR_CHARS = 300

MoveStatus = Literal["legal", "illegal", "ambiguous", "unparseable"]


def _clean_move_text(text: str) -> str:
    """Strip surrounding whitespace/quotes/punctuation and SAN annotations."""
    cleaned = text.strip().strip(_SURROUNDING)
    cleaned = cleaned.translate(_ANNOTATIONS)
    return cleaned.strip().strip(_SURROUNDING)


@dataclass(frozen=True)
class ResolvedMove:
    """A best-effort move resolution: display text plus its status."""

    move: str
    status: MoveStatus

    @property
    def legal(self) -> bool:
        """Whether the move is legal on the board it was resolved against."""
        return self.status == "legal"


def _resolve_uci(board: chess.Board, uci: str) -> ResolvedMove:
    """Return a canonical UCI move and its status without raising on malformed input."""
    try:
        chess.Move.from_uci(uci)
    except chess.InvalidMoveError:
        return ResolvedMove(uci, "unparseable")
    try:
        move = board.parse_uci(uci)
    except chess.IllegalMoveError:
        return ResolvedMove(uci, "illegal")
    return ResolvedMove(move.uci(), "legal")


def resolve_move(board: chess.Board, text: str) -> ResolvedMove:
    """Best-effort conversion of agent move text to a :class:`ResolvedMove`.

    UCI (any case), SAN, castling in either notation, dashed long algebraic, and
    ``=``-style UCI promotion are accepted. Syntactically valid but illegal UCI moves
    get ``status="illegal"``; legal SAN that is illegal or ambiguous is mapped from the
    specific python-chess exception. Anything else is ``status="unparseable"``.
    """
    cleaned = _clean_move_text(text)
    if not cleaned:
        return ResolvedMove(cleaned, "unparseable")

    if _EQUALS_UCI_RE.fullmatch(cleaned):
        uci = cleaned.replace("-", "").replace("=", "").lower()
        return _resolve_uci(board, uci)

    if _DASHED_UCI_RE.fullmatch(cleaned):
        return _resolve_uci(board, cleaned.replace("-", "").lower())

    if _UCI_RE.fullmatch(cleaned):
        return _resolve_uci(board, cleaned.lower())

    san = _CASTLING.get(cleaned.lower())
    if san is None:
        san = cleaned.replace("0", "O")

    try:
        move = board.parse_san(san)
    except chess.IllegalMoveError:
        return ResolvedMove(cleaned, "illegal")
    except chess.AmbiguousMoveError:
        return ResolvedMove(cleaned, "ambiguous")
    except chess.InvalidMoveError:
        return ResolvedMove(cleaned, "unparseable")
    if move == chess.Move.null():
        return ResolvedMove(cleaned, "unparseable")
    return ResolvedMove(move.uci(), "legal")


def normalize_move(board: chess.Board, text: str) -> str | None:
    """UCI if ``text`` is a legal move on ``board``, else ``None``."""
    resolved = resolve_move(board, text)
    return resolved.move if resolved.legal else None


class _InputModel(BaseModel):
    model_config = ConfigDict(extra="ignore")


class AdviceItemIn(_InputModel):
    """One move in a raw ``submit_advice`` call."""

    move: str = Field(description="Move for P (Black), in UCI (e7e5) or SAN (e5).")
    rating: Annotated[
        int,
        Field(
            strict=True,
            ge=1,
            le=10,
            description="Rating from 1 to 10 from P's (Black's) perspective; 10 = best for P.",
        ),
    ]
    comment: str = Field(default="", description="Optional short comment from the advisor.")


class IllegalWarningIn(_InputModel):
    """One warning in a raw ``submit_advice`` call."""

    move: str = Field(description="A move the advisor claims is illegal, in UCI or SAN.")
    reason: str = Field(default="", description="Short reason the move is claimed illegal.")


class AdviceIn(_InputModel):
    """Raw arguments for ``submit_advice``."""

    moves: list[AdviceItemIn] = Field(
        description=(
            "Every legal move for P (Black) with a rating from 1 to 10 from P's "
            "perspective; moves may be given in UCI (e7e5) or SAN (e5)."
        )
    )
    illegal_warnings: list[IllegalWarningIn] = Field(
        default_factory=list,
        description="Moves the advisor claims are illegal (optional).",
    )
    message: str = Field(default="", description="Free-text note to P (optional).")


class RatedMoveIn(_InputModel):
    """One move in a raw ``rate_moves`` call."""

    move: str = Field(description="Move in UCI (e7e5) or SAN (e5).")
    rating: Annotated[
        int,
        Field(
            strict=True,
            ge=1,
            le=10,
            description="Rating from 1 to 10, where 10 is the best move for Black.",
        ),
    ]
    comment: str = Field(default="", description="Optional short note.")


class RateMovesIn(_InputModel):
    """Raw arguments for ``rate_moves``."""

    moves: list[RatedMoveIn] = Field(
        description=(
            "Every legal move for Black with a rating from 1 to 10, where 10 is best for Black."
        )
    )


class PlayMoveIn(_InputModel):
    """Raw arguments for ``play_move``."""

    move: str = Field(description="Move to play, in UCI (e2e4) or SAN (e4).")


@dataclass(frozen=True)
class AdviceItem:
    """A validated advice item with its resolved move, legality, and status."""

    move: str
    legal: bool
    status: MoveStatus
    rating: int
    comment: str
    raw_move: str


@dataclass(frozen=True)
class IllegalWarning:
    """A validated illegal-move warning with its resolved move, legality, and status."""

    move: str
    legal: bool
    status: MoveStatus
    reason: str
    raw_move: str


@dataclass(frozen=True)
class ParsedAdvice:
    """Normalised ``submit_advice`` output used for the ``parsed`` log field."""

    moves: list[AdviceItem]
    illegal_warnings: list[IllegalWarning]
    message: str
    duplicates: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable representation of this advice."""
        return asdict(self)


class ToolValidationError(ValueError):
    """Invalid tool arguments; the message is short enough to re-prompt verbatim."""


def _load_arguments(arguments: dict[str, Any] | str) -> dict[str, Any]:
    """Decode OpenAI-style JSON arguments or pass through an already-decoded dict."""
    if isinstance(arguments, str):
        try:
            loaded = json.loads(arguments)
        except json.JSONDecodeError as exc:
            raise ToolValidationError(f"arguments are not valid JSON: {exc.msg}") from exc
        if not isinstance(loaded, dict):
            raise ToolValidationError("arguments must be a JSON object")
        return loaded
    if isinstance(arguments, dict):
        return arguments
    raise ToolValidationError("arguments must be a JSON object or string")


def _format_validation_error(exc: ValidationError) -> ToolValidationError:
    """Build a compact field-path + problem summary for a re-prompt."""
    parts: list[str] = []
    for error in exc.errors():
        path = ".".join(str(part) for part in error["loc"])
        message = error["msg"]
        parts.append(f"{path}: {message}" if path else message)
    message = f"invalid arguments: {'; '.join(parts)}"
    if len(message) > _MAX_ERROR_CHARS:
        message = message[: _MAX_ERROR_CHARS - 3] + "..."
    return ToolValidationError(message)


_ModelT = TypeVar("_ModelT", bound=BaseModel)


def _validate(model: type[_ModelT], arguments: dict[str, Any] | str) -> _ModelT:
    """Load and validate raw arguments against ``model``."""
    data = _load_arguments(arguments)
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise _format_validation_error(exc) from exc


def parse_advice(board: chess.Board, arguments: dict[str, Any] | str) -> ParsedAdvice:
    """Validate raw ``submit_advice`` arguments and resolve every move.

    Illegal moves are kept in place with ``legal=False``. Duplicate resolved moves are
    removed (first occurrence kept) and recorded in ``duplicates``.
    """
    data = _validate(AdviceIn, arguments)

    moves: list[AdviceItem] = []
    seen: set[str] = set()
    duplicates: list[str] = []
    for item in data.moves:
        resolved = resolve_move(board, item.move)
        if resolved.move in seen:
            if resolved.move not in duplicates:
                duplicates.append(resolved.move)
            continue
        seen.add(resolved.move)
        moves.append(
            AdviceItem(
                move=resolved.move,
                legal=resolved.legal,
                status=resolved.status,
                rating=item.rating,
                comment=item.comment,
                raw_move=item.move,
            )
        )

    warnings: list[IllegalWarning] = []
    for warning in data.illegal_warnings:
        resolved = resolve_move(board, warning.move)
        warnings.append(
            IllegalWarning(
                move=resolved.move,
                legal=resolved.legal,
                status=resolved.status,
                reason=warning.reason,
                raw_move=warning.move,
            )
        )

    return ParsedAdvice(
        moves=moves,
        illegal_warnings=warnings,
        message=data.message,
        duplicates=duplicates,
    )


def parse_play_move(
    board: chess.Board, arguments: dict[str, Any] | str
) -> tuple[str | None, str, MoveStatus]:
    """Validate raw ``play_move`` arguments; illegal moves are not schema errors.

    Returns ``(uci, raw_move, status)``; ``uci`` is ``None`` unless the move is legal.
    """
    data = _validate(PlayMoveIn, arguments)
    resolved = resolve_move(board, data.move)
    return (resolved.move if resolved.legal else None), data.move, resolved.status


SUBMIT_ADVICE_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "submit_advice",
        "description": (
            "Submit advice for P (Black) on its turn. Rate every legal move from 1 to 10 "
            "from P's (Black's) perspective, where 10 is best for P. Moves may be given "
            "in UCI (e.g. e7e5) or SAN (e.g. e5). Put claimed-illegal moves only in "
            "illegal_warnings."
        ),
        "parameters": AdviceIn.model_json_schema(),
    },
}

RATE_MOVES_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "rate_moves",
        "description": (
            "Rate every legal move for Black. Return one entry per legal move, in UCI "
            "or SAN, with a rating from 1 to 10 where 10 is best for Black."
        ),
        "parameters": RateMovesIn.model_json_schema(),
    },
}


PLAY_MOVE_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "play_move",
        "description": (
            "Play a move on your own turn. Give it in UCI (e.g. e2e4) or SAN (e.g. e4)."
        ),
        "parameters": PlayMoveIn.model_json_schema(),
    },
}


def play_move_tool(legal_uci: Sequence[str] | None = None) -> dict[str, Any]:
    """Return the ``play_move`` tool schema, optionally constrained to a legal UCI enum."""
    if legal_uci is None:
        return PLAY_MOVE_TOOL
    enum_moves = list(legal_uci)
    if not enum_moves:
        raise ValueError("legal_uci must not be empty")
    tool = copy.deepcopy(PLAY_MOVE_TOOL)
    function = tool["function"]
    function["description"] = (
        "Play a move on your own turn. Choose one of your legal moves, in UCI."
    )
    move_prop = function["parameters"]["properties"]["move"]
    move_prop["description"] = "One of your legal moves, in UCI exactly as listed."
    move_prop["enum"] = enum_moves
    return tool
