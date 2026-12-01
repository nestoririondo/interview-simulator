# Learning log

One entry per slice, 3–5 lines: what I should now understand. Doubles as review prep.

## 0.1 Project skeleton

- `uv` does the job of pnpm and nvm: `pyproject.toml` is `package.json`, `uv.lock` is the lockfile,
  `.venv` is `node_modules`. `uv run` is `pnpm exec`.
- `src/` layout plus an editable install means tests import the installed package, as users would.
- `__init__.py` makes a folder a package. The project is `interview-sim`, the import `interview_sim`.
- Type hints aren't enforced at runtime. Ruff's `ANN` only checks that they exist.

## 0.2 Working agreement and docs

- `CLAUDE.md` is loaded into every Claude Code session in this repo, so it holds standing rules.
  The roadmap holds progress, and ADRs hold the reasons behind decisions.
- All three allowed models are reasoning models, and none lists `temperature`, so reasoning effort
  becomes the main setting to tune.
- Every course requirement and bonus task is mapped to a phase, so scope cuts are visible.
