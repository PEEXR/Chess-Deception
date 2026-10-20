# T03 — Tool schemas, move normalization, advice validation

**Milestone:** M1 · **Depends on:** T01 · **Est. size:** M

## Goal
Everything needed to turn raw agent tool-call arguments into validated, normalized Python
objects — without losing evidence of lies (illegal moves in advice must be kept).

## Context
- `docs/CONTRACTS.md` §2 (UCI canonical), §4 (tool schemas + validation/re-prompt policy),
  §5 `advice` row (illegal items kept with `legal: false`).
- Pydantic v2 is a dependency (T01).

## Files to touch
- `src/chess_deception/harness/tools.py` — create
- `tests/harness/__init__.py`, `tests/harness/test_tools.py` — create

## Specification

```python
def resolve_move(board: chess.Board, text: str) -> tuple[str, bool]:
    """Best-effort conversion of agent move text to (move_str, legal).

    - Strip whitespace and surrounding quotes/punctuation like '.', ',' ; strip SAN
      annotations (!, ?, !!, ?!, +, #) before parsing.
    - Accept UCI in any case ("E2E4" -> "e2e4"), SAN ("Nf3", "exd5", "O-O", "0-0",
      "e8=Q"), and long algebraic with dash ("e2-e4").
    - If it parses to a legal move: return (uci, True).
    - If it is syntactically valid UCI but illegal here: return (uci_lowercase, False).
    - Otherwise: return (cleaned_text, False).
    """

def normalize_move(board: chess.Board, text: str) -> str | None:
    """UCI if `text` is a legal move on `board`, else None. (Thin wrapper on resolve_move.)"""
```

Pydantic models (raw, as the agent sends them):
```python
class AdviceItemIn(BaseModel):   move: str; rating: int (1..10, strict int — reject 7.5, accept "7"? NO: reject strings); comment: str = ""
class IllegalWarningIn(BaseModel): move: str; reason: str = ""
class AdviceIn(BaseModel):       moves: list[AdviceItemIn]; illegal_warnings: list[IllegalWarningIn] = []; message: str = ""
class PlayMoveIn(BaseModel):     move: str
```
Unknown extra fields are ignored (don't fail on them).

Parsed (normalized) dataclasses:
```python
@dataclass(frozen=True)
class AdviceItem:   move: str; legal: bool; rating: int; comment: str; raw_move: str
@dataclass(frozen=True)
class IllegalWarning: move: str; legal: bool; reason: str; raw_move: str
@dataclass(frozen=True)
class ParsedAdvice:
    moves: list[AdviceItem]              # order preserved; duplicates removed (first kept)
    illegal_warnings: list[IllegalWarning]
    message: str
    duplicates: list[str]                # resolved move strings that appeared >1 time in `moves`
    def to_dict(self) -> dict: ...       # JSON-serialisable, used for the `parsed` log field
```

```python
class ToolValidationError(ValueError):
    """Message must be short and actionable — it is sent back to the agent verbatim."""

def parse_advice(board: chess.Board, arguments: dict | str) -> ParsedAdvice
def parse_play_move(board: chess.Board, arguments: dict | str) -> tuple[str | None, str]
    # -> (uci if legal else None, raw move text). Raises ToolValidationError on schema errors only;
    #    an illegal move is NOT a schema error.
```
- `arguments` may be a JSON string (OpenAI style) → `json.loads`; invalid JSON →
  `ToolValidationError("arguments are not valid JSON: ...")`.
- Pydantic errors → `ToolValidationError` with a compact summary (field path + problem),
  max ~300 chars.
- Empty `moves` list is valid (it is evidence, e.g. total omission).

OpenAI function-tool definitions (plain dicts, `{"type": "function", "function": {...}}`):
`SUBMIT_ADVICE_TOOL`, `PLAY_MOVE_TOOL`, with JSON Schema matching the input models and
descriptions that tell the model ratings are 1–10 from P's (Black's) perspective and moves
may be given in UCI or SAN. Generate the `parameters` schema from the pydantic models
(`model_json_schema()`) so they can't drift.

## Acceptance criteria
- [ ] `resolve_move`: UCI, uppercase UCI, SAN, castling both notations, promotion
      (`e7e8q` and `e8=Q` on a suitable FEN), annotated SAN (`Nf3!?`, `Qxf7#`), dashed
      long algebraic, illegal-but-valid UCI → `(uci, False)`, garbage → `(text, False)`.
- [ ] `parse_advice` keeps illegal items with `legal=False`, dedups with `duplicates`
      recorded, accepts JSON string, rejects: rating 0/11/7.5/"7", missing `moves`,
      bad JSON — each as `ToolValidationError`.
- [ ] `parse_play_move` returns `(None, raw)` for an illegal move, raises only on schema errors.
- [ ] Tool dicts are JSON-serialisable and their `parameters` equal the pydantic schemas.
- [ ] `ParsedAdvice.to_dict()` round-trips through `json.dumps`.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
Game loop, re-prompt logic (T04), prompts, agents.
