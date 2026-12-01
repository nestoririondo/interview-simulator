# 0001. Python tooling

**Status:** accepted, 2026-12-01

## Context

The project needs reproducible installs, linting, formatting, tests and type checking. I come from
TypeScript, where pnpm, ESLint, Prettier, Vitest and `tsc` do these jobs.

## Options

- **Environment:** `uv`, pip + venv, or Poetry.
- **Python version:** 3.13, or the newer 3.14 and 3.15.
- **Type checking:** none, or Pyright.

## Decision

- `uv` for the environment and dependencies, `ruff` for lint and format, `pytest` for tests.
- Python 3.13, pinned as `>=3.13,<3.14`.
- Pyright in basic mode, as a dev dependency. Added in slice 0.4.

## Consequences

- One tool manages Python, the virtual environment and the lockfile.
- Pyright catches wrong types, which Python ignores at runtime and Ruff's `ANN` rules don't check.
- Pyright is one more dev dependency, and basic mode is less strict than a strict `tsc` setup.
- DeepEval, `openai` and `httpx` don't declare support for 3.15, so 3.13 is the cautious choice, at
  the cost of newer language features.
