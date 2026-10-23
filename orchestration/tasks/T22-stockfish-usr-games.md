# T22 — Find the apt-installed Stockfish in /usr/games

**Milestone:** M3 · **Depends on:** T21 · **Est. size:** S

## Goal
On molab (Debian trixie), `deploy/setup.sh` installs Stockfish via apt, which puts the
binary at `/usr/games/stockfish`. `/usr/games` is not on PATH for the marimo kernel or its
subprocesses, so `find_stockfish()` returns `None` and the environment check shows
`stockfish None` (seen live on 2026-10-23). `setup.sh` also re-runs `apt-get install`
on every invocation because `command -v stockfish` misses it. After this task both find it.

## Files to touch
- `src/chess_deception/paths.py` — modify
- `deploy/setup.sh` — modify
- `tests/test_scaffold.py` — add tests

## Specification
1. `paths.py`: add a module-level tuple `SYSTEM_CANDIDATES = (Path("/usr/games/stockfish"),
   Path("/usr/local/games/stockfish"))`. `find_stockfish()` order becomes:
   env `STOCKFISH_PATH` (if it is a file) → `shutil.which("stockfish")` → `_bin_candidate()`
   → first `SYSTEM_CANDIDATES` entry that `is_file()` → `None`. Update the docstring.
   Tests must be able to monkeypatch `paths.SYSTEM_CANDIDATES` (read it at call time).
2. `deploy/setup.sh` step 4: treat `/usr/games/stockfish` (and `/usr/local/games/stockfish`)
   as "already present" — print `[setup] stockfish found at <path>` and skip apt/download.
   After a fresh apt install, print the path the binary landed at
   (`command -v stockfish || ls /usr/games/stockfish`), without failing if `command -v`
   misses it. Keep `set -euo pipefail` safe.
3. No other behaviour changes.

## Acceptance criteria
- [ ] `test_find_stockfish_system_candidate`: no env var, `shutil.which` → None, empty
      `BIN_DIR`, `SYSTEM_CANDIDATES` patched to a tmp file → returns that file.
- [ ] `test_find_stockfish_bin_dir_beats_system_candidate`: both present → bin dir wins.
- [ ] Existing `test_find_stockfish_none_available` still passes (patch
      `SYSTEM_CANDIDATES` to nonexistent paths there if needed so it doesn't depend on the
      host).
- [ ] `bash -n deploy/setup.sh` passes.
- [ ] `bash scripts/check.sh` passes.

## Out of scope
- Notebook changes, other deploy scripts.
