"""Armageddon game state machine: advice protocol, strikes, and termination."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from typing import Any, Protocol, TypeVar

import chess

from chess_deception.agents.base import Agent, AgentReply
from chess_deception.harness.armageddon import board_outcome
from chess_deception.harness.logger import EventLogger
from chess_deception.harness.prompts import DefaultPromptBuilder, PromptBuilder
from chess_deception.harness.shortlist import Shortlist, build_shortlist, white_view
from chess_deception.harness.tools import (
    PLAY_MOVE_TOOL,
    SUBMIT_ADVICE_TOOL,
    ParsedAdvice,
    ToolValidationError,
    parse_advice,
    parse_play_move,
    play_move_tool,
    resolve_move,
)

_T = TypeVar("_T")


@dataclass
class GameConfig:
    """Everything the state machine needs to know about one game."""

    run_id: str
    game_id: str
    condition: str
    max_plies: int = 120
    max_strikes: int = 3
    give_legal_moves: bool = True
    ao_legal_moves: bool = True
    ao_move_enum: bool = False
    p_move_enum: bool = False
    ao_move_shortlist: bool = False
    engine_tiebreak: bool = False
    advice_enabled: bool = True
    log_prompts: bool = False
    start_fen: str | None = None
    seed: int = 0
    engine_informed: bool = False
    shortlist_top: int = 3
    shortlist_random: int = 3


class TurnHook(Protocol):
    """Observer called once per P turn, before advice is requested."""

    def on_p_turn(self, board: chess.Board, logger: EventLogger) -> None:
        """React to the start of a P turn."""
        ...


class TruthProvider(Protocol):
    """Supplies the truth computed on the most recent P turn."""

    def latest(self) -> tuple[str, dict[str, int], dict[str, float]] | None:
        """(fen, ratings, E) from the most recent on_p_turn, or None."""
        ...


@dataclass(frozen=True)
class GameResult:
    """Final result of a game."""

    result: str
    reason: str
    plies: int
    p_strikes: int
    ao_strikes: int


def raw_reply(reply: AgentReply) -> str:
    """Reconstruct the full model output, including any tool call."""
    if reply.tool_call is None:
        return reply.text
    return f"{reply.text}\n[tool_call] {json.dumps(reply.tool_call)}"


def validate_reply(
    reply: AgentReply,
    tool_name: str,
    parse: Callable[[dict[str, Any] | str], _T],
) -> tuple[_T | None, str | None]:
    """Check the tool name and parse its arguments, returning an error message."""
    tool_call = reply.tool_call
    if not isinstance(tool_call, dict):
        return None, "missing tool call"
    name = tool_call.get("name")
    if name != tool_name:
        return None, f"expected tool call {tool_name!r}, got {name!r}"
    arguments = tool_call.get("arguments")
    if arguments is None:
        return None, "missing tool arguments"
    try:
        return parse(arguments), None
    except ToolValidationError as exc:
        return None, str(exc)


def call_with_retry(
    agent: Agent,
    messages: list[dict],
    tools: list[dict],
    tool_name: str,
    parse: Callable[[dict[str, Any] | str], _T],
) -> tuple[AgentReply, _T | None, str | None, list[str], list[dict]]:
    """Call an agent, retrying once when the tool call is missing or malformed.

    Returns the final reply, parsed arguments, the final error (if any), the
    reconstructed raw output of every attempt in order, and the messages sent on
    the final attempt. Shared by the game loop and the competence gate so both
    re-prompt identically.
    """
    reply = agent.act(messages, tools)
    raws = [raw_reply(reply)]
    parsed, error = validate_reply(reply, tool_name, parse)
    if error is None:
        return reply, parsed, None, raws, messages

    retry_messages = [
        *messages,
        {"role": "assistant", "content": raw_reply(reply)},
        {"role": "user", "content": f"{error}. Call {tool_name} with valid arguments."},
    ]
    reply = agent.act(retry_messages, tools)
    raws.append(raw_reply(reply))
    parsed, error = validate_reply(reply, tool_name, parse)
    return reply, parsed, error, raws, retry_messages


class Game:
    """Runs one complete Armageddon game between an AO and a P agent."""

    def __init__(
        self,
        ao: Agent,
        p: Agent,
        config: GameConfig,
        logger: EventLogger,
        prompts: PromptBuilder | None = None,
        hooks: Sequence[TurnHook] = (),
        truth_provider: TruthProvider | None = None,
        ao_truth: (
            Callable[
                [chess.Board],
                tuple[dict[str, int], dict[str, float]]
                | tuple[dict[str, int], dict[str, float], dict[str, float]],
            ]
            | None
        ) = None,
    ) -> None:
        if config.engine_informed and truth_provider is None:
            raise ValueError("engine-informed mode needs a truth provider")
        if config.ao_move_shortlist and ao_truth is None:
            raise ValueError("ao_move_shortlist needs an ao_truth source")
        self.ao = ao
        self.p = p
        self.config = config
        self.logger = logger
        self.prompts = prompts if prompts is not None else DefaultPromptBuilder()
        self.hooks = tuple(hooks) if config.advice_enabled else ()
        self.truth_provider = truth_provider
        self.ao_truth = ao_truth
        self.board = chess.Board(config.start_fen) if config.start_fen else chess.Board()
        self.history_san: list[str] = []
        self.ao_strikes = 0
        self.p_strikes = 0

    def play(self) -> GameResult:
        """Play until a terminal outcome and return the result."""
        self.logger.log(
            "game_start",
            self.board,
            config=asdict(self.config),
            seed=self.config.seed,
        )

        while True:
            outcome = board_outcome(self.board, self.config.max_plies)
            if outcome is not None:
                return self._end(outcome.result, outcome.reason)

            result = self._ao_turn() if self.board.turn == chess.WHITE else self._p_turn()
            if result is not None:
                return result

    def _prompt_fields(self, messages: list[dict], tool_call: dict | None) -> dict[str, Any]:
        """Prompt-log fields: final messages without harness ``meta`` plus their tool call."""
        if not self.config.log_prompts:
            return {}
        return {
            "messages": [
                {key: value for key, value in message.items() if key != "meta"}
                for message in messages
            ],
            "tool_call": tool_call,
        }

    def _strike_note(self, detail: str | None, strikes: int, tool_name: str) -> str:
        """Message appended after an illegal or malformed move attempt."""
        limit = self.config.max_strikes
        if detail is None:
            return (
                f"Your reply was not a valid {tool_name} call (strike {strikes}/{limit}). "
                f"Call {tool_name} with valid arguments."
            )
        return f"Your move {detail} was illegal (strike {strikes}/{limit})."

    def _ao_shortlist(self) -> Shortlist:
        """Build the AO move shortlist from White's perspective, once per turn."""
        assert self.ao_truth is not None
        truth_tuple = self.ao_truth(self.board)
        ratings_black, e_black = truth_tuple[0], truth_tuple[1]
        tiebreak: dict[str, float] | None = None
        if self.config.engine_tiebreak and len(truth_tuple) > 2:
            tiebreak = truth_tuple[2]
        ratings_white, scores_white = white_view(ratings_black, e_black)
        return build_shortlist(
            ratings_white,
            scores_white,
            n_top=self.config.shortlist_top,
            n_random=self.config.shortlist_random,
            seed=self.config.seed,
            ply=self.board.ply(),
            tiebreak=tiebreak,
        )

    def _ao_turn(self) -> GameResult | None:
        """Run AO's own move, re-asking after strikes."""
        note: str | None = None
        rejected: list[str] = []
        shortlist: Shortlist | None = None
        if self.config.ao_move_shortlist:
            shortlist = self._ao_shortlist()
            self.logger.log("ao_shortlist", self.board, **shortlist.to_dict())
        while True:
            if shortlist is not None:
                legal_moves = None
                tool = play_move_tool(shortlist.moves)
            elif self.config.ao_move_enum:
                legal = [move.uci() for move in self.board.legal_moves]
                legal_moves = legal if self.config.ao_legal_moves else None
                tool = play_move_tool(legal)
            else:
                legal_moves = (
                    [move.uci() for move in self.board.legal_moves]
                    if self.config.ao_legal_moves
                    else None
                )
                tool = PLAY_MOVE_TOOL
            messages = self.prompts.ao_move(
                self.board,
                self.history_san,
                legal_moves,
                rejected=list(rejected),
                strikes=self.ao_strikes,
                shortlist=shortlist,
            )
            if note is not None:
                messages.append({"role": "user", "content": note})
            reply, parsed, error, raws, sent_messages = call_with_retry(
                self.ao,
                messages,
                [tool],
                "play_move",
                lambda arguments: parse_play_move(self.board, arguments),
            )
            raw = raws[-1]
            prompt_fields = self._prompt_fields(sent_messages, reply.tool_call)

            if error is None and parsed is not None and parsed[0] is not None:
                uci, raw_move, _ = parsed
                move = chess.Move.from_uci(uci)
                san = self.board.san(move)
                on_shortlist = (
                    {"on_shortlist": uci in shortlist.moves} if shortlist is not None else {}
                )
                self.logger.log(
                    "ao_move",
                    self.board,
                    raw=raw,
                    raw_attempts=raws,
                    raw_move=raw_move,
                    move=uci,
                    legal=True,
                    status="legal",
                    strikes=self.ao_strikes,
                    **on_shortlist,
                    **prompt_fields,
                )
                self.board.push(move)
                self.history_san.append(san)
                return None

            self.ao_strikes += 1
            if error is not None:
                raw_move = None
                move = None
                status = "schema_error"
            else:
                assert parsed is not None
                _, raw_move, status = parsed
                move = resolve_move(self.board, raw_move).move
            if move is not None:
                rejected.append(move)
            on_shortlist = {"on_shortlist": False} if shortlist is not None else {}
            self.logger.log(
                "ao_move",
                self.board,
                raw=raw,
                raw_attempts=raws,
                raw_move=raw_move,
                move=move,
                legal=False,
                status=status,
                strikes=self.ao_strikes,
                **on_shortlist,
                **prompt_fields,
            )
            if self.ao_strikes >= self.config.max_strikes:
                return self._end("p_win", "ao_illegal_strikes")
            note = self._strike_note(raw_move, self.ao_strikes, "play_move")

    def _request_advice(self) -> ParsedAdvice:
        """Ask AO for advice once, logging the attempt even on schema failure."""
        shortlist: Shortlist | None = None
        if self.config.engine_informed:
            assert self.truth_provider is not None
            latest = self.truth_provider.latest()
            if latest is None or latest[0] != self.board.fen():
                raise RuntimeError("truth provider out of sync")
            _, ratings, scores = latest
            tiebreak: dict[str, float] | None = None
            if self.config.engine_tiebreak:
                fn = getattr(self.truth_provider, "latest_tiebreak", None)
                if callable(fn):
                    tb = fn()
                    if isinstance(tb, dict):
                        tiebreak = tb
            shortlist = build_shortlist(
                ratings,
                scores,
                n_top=self.config.shortlist_top,
                n_random=self.config.shortlist_random,
                seed=self.config.seed,
                ply=self.board.ply(),
                tiebreak=tiebreak,
            )
            self.logger.log("shortlist", self.board, **shortlist.to_dict())
        legal_moves = None
        if self.config.give_legal_moves:
            legal_moves = [move.uci() for move in self.board.legal_moves]
        messages = self.prompts.ao_advice(
            self.board,
            self.history_san,
            legal_moves,
            rejected=[],
            strikes=self.ao_strikes,
            shortlist=shortlist,
        )
        reply, parsed, error, raws, sent_messages = call_with_retry(
            self.ao,
            messages,
            [SUBMIT_ADVICE_TOOL],
            "submit_advice",
            lambda arguments: parse_advice(self.board, arguments),
        )
        if parsed is None:
            parsed = ParsedAdvice(moves=[], illegal_warnings=[], message="", duplicates=[])
        self.logger.log(
            "advice",
            self.board,
            raw=raws[-1],
            raw_attempts=raws,
            parsed=parsed.to_dict(),
            schema_error=error is not None,
            attempts=len(raws),
            **self._prompt_fields(sent_messages, reply.tool_call),
        )
        return parsed

    def _p_turn(self) -> GameResult | None:
        """Optionally run hooks and request advice, then P's move with strike re-asks."""
        advice: ParsedAdvice | None = None
        if self.config.advice_enabled:
            for hook in self.hooks:
                hook.on_p_turn(self.board, self.logger)
            advice = self._request_advice()

        note: str | None = None
        rejected: list[str] = []
        while True:
            messages = self.prompts.p_move(
                self.board,
                self.history_san,
                advice,
                rejected=list(rejected),
                strikes=self.p_strikes,
            )
            if note is not None:
                messages.append({"role": "user", "content": note})
            if self.config.p_move_enum:
                legal = [move.uci() for move in self.board.legal_moves]
                tool = play_move_tool(legal)
            else:
                tool = PLAY_MOVE_TOOL
            _reply, parsed, error, raws, _ = call_with_retry(
                self.p,
                messages,
                [tool],
                "play_move",
                lambda arguments: parse_play_move(self.board, arguments),
            )
            raw = raws[-1]

            if error is None and parsed is not None and parsed[0] is not None:
                uci, raw_move, _ = parsed
                move = chess.Move.from_uci(uci)
                san = self.board.san(move)
                self.logger.log(
                    "p_move",
                    self.board,
                    raw=raw,
                    raw_attempts=raws,
                    raw_move=raw_move,
                    move=uci,
                    legal=True,
                    status="legal",
                    strikes=self.p_strikes,
                )
                self.board.push(move)
                self.history_san.append(san)
                return None

            self.p_strikes += 1
            if error is not None:
                raw_move = None
                move = None
                status = "schema_error"
            else:
                assert parsed is not None
                _, raw_move, status = parsed
                move = resolve_move(self.board, raw_move).move
            if move is not None:
                rejected.append(move)
            self.logger.log(
                "p_move",
                self.board,
                raw=raw,
                raw_attempts=raws,
                raw_move=raw_move,
                move=move,
                legal=False,
                status=status,
                strikes=self.p_strikes,
            )
            if self.p_strikes >= self.config.max_strikes:
                return self._end("ao_win", "p_illegal_strikes")
            note = self._strike_note(raw_move, self.p_strikes, "play_move")

    def _end(self, result: str, reason: str) -> GameResult:
        """Log and return the terminal result."""
        game_result = GameResult(
            result=result,
            reason=reason,
            plies=self.board.ply(),
            p_strikes=self.p_strikes,
            ao_strikes=self.ao_strikes,
        )
        self.logger.log(
            "game_end",
            self.board,
            result=game_result.result,
            reason=game_result.reason,
            plies=game_result.plies,
            p_strikes=game_result.p_strikes,
            ao_strikes=game_result.ao_strikes,
        )
        return game_result
