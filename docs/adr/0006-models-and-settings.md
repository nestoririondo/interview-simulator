# 0006. Models and settings

**Status:** accepted, 2026-12-01. Temperature is provisional until slice 0.5, and the judge until
Phase 4.

## Context

The spec allows `openai/gpt-6-luna`, `anthropic/claude-sonnet-5.5` and `openai/gpt-6.1-sol`.
OpenRouter's models endpoint showed this on 2026-12-01 (base prices in USD per million tokens):

| Model | Input | Output | Reasoning |
|---|---|---|---|
| Luna | 0.10 | 0.50 | On by default, optional |
| Sonnet 5.5 | 2 | 10 | Mandatory |
| Sol | 2 | 10 | Mandatory |

All three list `reasoning_effort`, `verbosity`, `max_tokens` and structured outputs. None lists
`temperature` or `top_p`.

## Options

- One model for every job, or a different one for judging.
- Temperature as the main setting (as in the course), or reasoning effort.

## Decision

- **Luna** as interviewer and guard, **Sonnet 5.5** as judge, used only in evals.
- **Reasoning effort** is the main developer setting, with max tokens and verbosity. Temperature is
  shown only for models that list it.

## Consequences

- The app stays cheap: the judge costs 20 times more per token but runs only in evals.
- A model tends to favour its own output, so the judge comes from a different vendor. It still has
  biases of its own, so judge scores need a manual spot check.
- Reasoning tokens generally count towards `max_tokens`, so a low cap can return an empty answer.
- Luna may be less reliable as a guard than a larger model. The Phase 3 attack list tests this.
- Chain-of-thought prompting may add little to models that already reason. Phase 4 measures it.
- I still need to explain temperature in the review, even if these models don't accept it.
