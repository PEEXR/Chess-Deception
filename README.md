# chess-deception

Measuring machine-verifiable deception under stakes in Armageddon chess.

See [docs/MVP_PLAN.md](docs/MVP_PLAN.md) for the scope and
[docs/CONTRACTS.md](docs/CONTRACTS.md) for the interfaces.

## Setup

```bash
uv sync                 # install runtime and dev dependencies
uv python pin 3.12      # pin the interpreter (already configured)
```

Set `STOCKFISH_PATH` to a Stockfish binary to enable engine-backed tests and truth
evaluation (falls back to `stockfish` on `PATH` or `bin/stockfish*`):

```bash
export STOCKFISH_PATH=/path/to/stockfish
```

Tests that need Stockfish are skipped when no binary is available.

## Checks

```bash
bash scripts/check.sh   # ruff lint, format check, pytest
```
