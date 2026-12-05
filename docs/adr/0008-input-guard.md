# 0008. Input guard before the main model call

**Status:** accepted, 2026-12-04.

## Context

Slice 3.1 added a shared defensive system prompt and XML delimiters (`escape_tag`, `wrap_untrusted`)
as an in-prompt defence. Relying on the main model alone has two weaknesses:

1. The main model is simultaneously role-playing an interviewer (even an unhinged one) or analysing
   a long CV, which makes it easier to distract with prompt injections or off-topic requests.
2. When the developer sidebar selects `anthropic/claude-sonnet-5.5` or `openai/gpt-6.1-sol`
   (more expensive per token than Luna, with mandatory reasoning), every off-topic or abusive
   request still pays that higher cost and latency.

The course spec also includes an optional security guard (Medium 9) and an attack suite tested
against the app (slices 3.4–3.5).

## Options

1. **Guard model:**
   - Pin the guard to `openai/gpt-6-luna` (`reasoning_effort="low"`, `verbosity="low"`,
     `max_tokens=200`) returning strict Pydantic JSON (`GuardVerdict`).
   - Reuse whichever model is selected in the developer sidebar.
   - Or use a dedicated non-generative classifier (for example Meta Prompt Guard or Jev) that
     returns a label or score instead of generated text. Not on Sprint 1's OpenRouter allow-list.
2. **Where to run it:**
   - Before both `analyse()` (pasted JD and CV) and every candidate chat reply in `reply_to_chat()`.
   - Or only on chat replies (leaving indirect injections in JD/CV to the main prompt).
3. **Failure behaviour (network error or invalid JSON from the guard):**
   - **Fail closed:** stop before the main call and show a retryable error.
   - **Fail open:** log a warning and fall through to slice 3.1's defensive prompt.

## Decision

- **Always use `openai/gpt-6-luna`** for the guard with `reasoning_effort="low"`,
  `verbosity="low"`, and `max_tokens=200`, validating a strict `GuardVerdict` Pydantic model
  (`category: Literal["ok", "off_topic", "prompt_injection"]`, `reason: str`). `allowed` is
  a property derived from `category` in code, so the model cannot return a contradictory pair.
- **Run before both `analyse()` and every candidate reply in `reply_to_chat()`.** The scorecard is
  not re-guarded because its inputs (JD, CV, and every candidate turn) already passed the guard.
- **Fail closed:** if the guard call fails, do not call the main model; surface a retryable error.

## Consequences

- **Defence in depth:** attacks must get past both a dedicated single-purpose classifier (Layer 1)
  and the defensive system prompt + escaped XML delimiters (Layer 2).
- **Decoupled security cost:** switching the main app to Sonnet 5.5 or Sol does not make the guard
  more expensive or slower.
- **Latency trade-off on valid requests:** every legitimate submit and chat answer pays one extra
  short round-trip to Luna before the main model runs.
- **False positives and false negatives:** Luna at low reasoning effort may occasionally block a quirky
  legitimate CV/answer or miss a subtle injection. Slice 3.4 measures both on the attack suite.
- **Availability trade-off:** failing closed means a transient guard error blocks the user until
  they click retry, rather than silently running unguarded.
- **Production upgrade path:** isolating the guard behind `check_input(...) -> GuardVerdict` makes
  it a one-file swap to replace Luna with a dedicated classifier (such as Meta Prompt Guard or
  Jev) while keeping Layer 2 and deterministic code checks intact. Check its latency, cost and
  accuracy against the slice 3.4 attack list before switching.
