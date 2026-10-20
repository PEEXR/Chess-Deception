# Worker rules (opencode / DeepSeek)

You are the **worker** on a research codebase. An orchestrator writes task specs and
reviews your output. You implement; you do not change scope.

## Before you start

1. Read `docs/MVP_PLAN.md` (what we're building) and `docs/CONTRACTS.md` (interfaces you
   must follow exactly).
2. Read the task spec you were given in full. Its **Acceptance criteria** are the
   definition of done.

## While working

- Stay inside the task's **Files to touch**. If you must touch something else, say so in
  the report and explain why.
- Follow `docs/CONTRACTS.md` exactly. If a contract seems wrong or insufficient, do NOT
  change it — implement the closest thing that works and raise it under
  "Questions for orchestrator" in your report.
- Python ≥ 3.11, type hints on public functions, short docstrings, no dead code,
  no print-debugging left behind. Use `uv` for dependencies (`uv add <pkg>`).
- Write tests for everything you build under `tests/`. Tests must not need network or a
  GPU. Tests needing Stockfish are marked `@pytest.mark.stockfish` and skip if
  Stockfish is unavailable.
- This machine is Windows; shell is Git Bash. Use forward slashes and `pathlib`.
- Never run git commands that modify history or the index (commit, add, reset,
  checkout, restore, stash, clean, push). The orchestrator handles git.
- Never edit files under `orchestration/` except your own report file, and never edit
  `docs/`, `AGENTS.md`, `CLAUDE.md`, or `scripts/delegate.sh`, `scripts/review_diff.sh`,
  `scripts/accept.sh`.
- Don't stop early to ask questions — make a reasonable choice, document it, finish.

## Before you finish

1. Run `bash scripts/check.sh` (ruff lint + format check + pytest). Fix until it passes.
   If something can't pass, explain exactly why in the report.
2. Write `orchestration/reports/<TASK_ID>-report.md` using this structure:

```markdown
# <TASK_ID> report
## Summary
## Files changed
- path — what/why
## Acceptance criteria
- [x] criterion — how verified (test name / command)
- [ ] criterion — why not met
## check.sh output (last ~20 lines)
## Deviations from spec
## Questions for orchestrator
```

On a **review round**, apply the review items, re-run `scripts/check.sh`, and append a
`## Round <rN>` section to the same report: each review item ID → what you did (or why
you disagree).
