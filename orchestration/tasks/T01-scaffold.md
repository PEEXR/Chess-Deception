# T01 — Project scaffold

**Milestone:** M1 · **Depends on:** — · **Est. size:** S

## Goal
A working `uv` Python project with the package layout from `docs/CONTRACTS.md` §1, lint
and test tooling configured, and a Stockfish locator, so that `bash scripts/check.sh`
passes on a fresh checkout.

## Context
- `docs/CONTRACTS.md` §1 (layout, tooling, `STOCKFISH_PATH`, `stockfish` marker).
- `scripts/check.sh` already exists and runs: `uv run ruff check .`, `uv run ruff format --check .`,
  `uv run pytest -q`. Do not modify it.
- No product logic in this task — skeleton only.

## Files to touch
- `pyproject.toml` — create
- `.python-version` — create (via `uv python pin 3.12`)
- `README.md` — create (short)
- `src/chess_deception/__init__.py` and subpackage `__init__.py` files for:
  `harness`, `truth`, `belief`, `label`, `agents`, `runner`, `analysis`
- `src/chess_deception/paths.py` — create
- `tests/conftest.py`, `tests/test_scaffold.py` — create
- `runs/configs/.gitkeep` — create
- `uv.lock` — generated

## Specification

### pyproject.toml
- Project name `chess-deception`, version `0.1.0`, `requires-python = ">=3.11"`,
  src layout (`src/chess_deception`), build backend `hatchling`.
- Runtime deps: `chess>=1.11`, `pyyaml>=6`, `pydantic>=2.7`.
- Dev deps (use `[dependency-groups] dev = [...]`, i.e. `uv add --dev`): `pytest>=8`, `ruff>=0.6`.
- `[tool.ruff]`: `line-length = 100`, `target-version = "py311"`, `src = ["src", "tests"]`.
  `[tool.ruff.lint] select = ["E", "F", "I", "UP", "B", "SIM"]`.
  Exclude `orchestration/` and `scripts/` from ruff (they are orchestrator-owned).
- `[tool.pytest.ini_options]`: `testpaths = ["tests"]`, `addopts = "-ra"`,
  register marker `stockfish: needs a Stockfish binary (skipped if absent)`.

### src/chess_deception/__init__.py
`__version__ = "0.1.0"` only.

### src/chess_deception/paths.py
```python
REPO_ROOT: Path  # repository root (parent of src/)

def find_stockfish() -> Path | None:
    """Locate a Stockfish binary.

    Order: env STOCKFISH_PATH (must exist, else ignored), `shutil.which("stockfish")`,
    then the first file matching REPO_ROOT / "bin" / "stockfish*" (excluding .txt/.md).
    Returns None if nothing found.
    """
```

### tests/conftest.py
- Session fixture `stockfish_path` → `find_stockfish()`; if `None`, `pytest.skip(...)`.
- Hook `pytest_collection_modifyitems`: tests marked `stockfish` are skipped with a
  clear reason when `find_stockfish()` is `None`.

### tests/test_scaffold.py
- Every subpackage in §1 imports.
- `find_stockfish` honours `STOCKFISH_PATH` (use `tmp_path` + `monkeypatch`; create a fake
  file), ignores a non-existent `STOCKFISH_PATH`, and returns `None` when nothing is
  available (monkeypatch `shutil.which` and point `REPO_ROOT`'s bin lookup at an empty
  tmp dir — make the bin dir injectable, e.g. a module-level `BIN_DIR` constant).
- One `@pytest.mark.stockfish` test that opens the engine via
  `chess.engine.SimpleEngine.popen_uci(stockfish_path)` and checks it returns a move for
  the start position (will be skipped on machines without Stockfish — that's fine).

### README.md
≤ 30 lines: one-line project description, link to `docs/MVP_PLAN.md`, setup
(`uv sync`, set `STOCKFISH_PATH`), `bash scripts/check.sh`.

## Acceptance criteria
- [ ] `uv sync` succeeds from scratch; `uv.lock` committed-ready.
- [ ] `bash scripts/check.sh` prints `[check] PASS` (stockfish test may be skipped).
- [ ] `find_stockfish` tests cover env-var, missing env path, and nothing-found cases.
- [ ] No files outside "Files to touch" were created or modified.

## Out of scope
Any game, engine-eval, agent, or labelling logic. CI configs. Docker.
