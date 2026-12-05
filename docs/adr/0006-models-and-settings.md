# 0006. Models and settings

**Status:** accepted, 2026-12-01. Temperature tested on Luna in slice 0.5. Amended 2026-12-05: the
judge choice was provisional until Phase 4 and is now settled in
[ADR 0010](0010-eval-judge.md) (Sonnet 5.5, as planned here).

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

## Evidence: temperature on Luna (slice 0.5, 2026-12-01)

One call each with `scripts/raw_call.py`, with `max_tokens` and `reasoning` unchanged:

| `temperature` | `require_parameters` | Result |
|---|---|---|
| not sent | false | 200 |
| not sent | true | 200 |
| 0.5 | false | 200 |
| 0.5 | true | 404, failed at "Filter by Parameters" |

- Adding temperature is what made the strict request fail: no available endpoint declares support.
- Without strict mode the request succeeds, and nothing in the response says whether temperature was
  used. A slider would look like it works. One call per setting can't show an effect either way.
- Sonnet 5.5 and Sol weren't tested. For them we rely on OpenRouter's list.
- The reply reported 0 reasoning tokens at low effort, and included its cost in `usage.cost`.

## Consequences

- The app stays cheap: the judge costs 20 times more per token but runs only in evals.
- A model tends to favour its own output, so the judge comes from a different vendor. It still has
  biases of its own, so judge scores need a manual spot check.
- Reasoning tokens generally count towards `max_tokens`, so a low cap can return an empty answer.
- Luna may be less reliable as a guard than a larger model. The Phase 3 attack list tests this.
- Chain-of-thought prompting may add little to models that already reason. Phase 4 measures it.
- I still need to explain temperature in the review, even if these models don't accept it.
