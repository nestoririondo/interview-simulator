# 0010. LLM-as-a-judge model for DeepEval

**Status:** accepted, 2026-12-05.

## Context

Phase 4 compares our five fit-analysis system prompt variants (`zero_shot`, `few_shot`,
`chain_of_thought`, `role_persona`, `structured_output`) using DeepEval's G-Eval metrics on a
synthetic dataset of JD/CV pairs.

The default model under test is `openai/gpt-6-luna`. We need a judge model reached through
OpenRouter (ADR 0003) that can score each output reliably against our rubrics without introducing
unnecessary bias.

## Options

1. **Judge model (from the course allow-list in ADR 0006):**
   - `anthropic/claude-sonnet-5.5` — different vendor family from `openai/gpt-6-luna`, with
     mandatory reasoning and structured-output support.
   - `openai/gpt-6.1-sol` — frontier OpenAI model, strong grader, but same vendor family as Luna.
   - `openai/gpt-6-luna` — cheapest and fastest, but the exact same model grading its own outputs.
2. **How DeepEval reaches OpenRouter:**
   - A small custom `DeepEvalBaseLLM` subclass (`evals/judge.py`) reusing our existing
     `create_client()` / `load_settings()` OpenRouter configuration (and keeping `deepeval` strictly
     in the `dev` dependency group).
   - Or setting global `OPENAI_API_KEY` / `OPENAI_BASE_URL` environment variables to trick
     DeepEval's default OpenAI client into talking to OpenRouter.

## Decision

- **Use `anthropic/claude-sonnet-5.5` as the DeepEval judge model** via OpenRouter, with
  `reasoning_effort="low"` and `max_tokens=2000` (enough room for mandatory reasoning plus G-Eval's
  JSON score and explanation).
- **Wrap OpenRouter in a custom `DeepEvalBaseLLM` subclass (`evals/judge.py`)** that reuses
  `interview_sim.config.load_settings()` and `interview_sim.llm.client.create_client()`.
- **Keep `deepeval` in `[dependency-groups].dev` only** so the Streamlit app never imports eval
  tooling.

## Consequences

- **Reduced self-preference bias:** Grading OpenAI (`gpt-6-luna`) outputs with Anthropic
  (`claude-sonnet-5.5`) avoids a model systematically rewarding its own phrasing and style.
- **No extra secrets or env-var hacks:** Reusing `load_settings()` keeps `OPENROUTER_API_KEY` as
  the single credential and follows ADR 0003.
- **Higher eval cost than Luna:** Sonnet 5.5 costs more per call than Luna, so we keep the eval
  dataset small and explicit (never run inside `pytest`).
- **Residual judge bias:** LLM judges can still favour longer or more neatly formatted replies
  (*verbosity* and *position* bias), and Sonnet 5.5 would have self-bias if we later evaluate
  Sonnet 5.5 outputs. We document those limits in Phase 5 and keep deterministic checks alongside
  G-Eval.
