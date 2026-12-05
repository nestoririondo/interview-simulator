# Known weaknesses and possible improvements

Reviewed in slice 5.3, 2026-12-05. Each item says what is weak, why it matters and what would fix
it. The top items are also listed in the [README](../README.md#known-weaknesses).

## The prompt comparison is small

- **What:** 4 cases, 1 run per prompt and case, 1 judge ([`evals/results.md`](../evals/results.md)).
- **Why it matters:** The models are stochastic, so a gap of 0.85 against 0.83 is noise. Only the
  large gap (`structured_output`, 0.63) is suggestive.
- **Fix:** More cases, several runs per cell, and report the spread, not just the mean.

## An LLM judge may favour longer answers

- **What:** Verbosity bias. A different judge vendor avoids self-preference bias but not this one
  ([ADR 0010](adr/0010-eval-judge.md)).
- **Why it matters:** `role_persona` may score well partly because it writes richer prose.
- **Fix:** Check whether output length correlates with score across the 20 outputs, then add a rubric
  line that says not to reward length, or run a controlled test with equal content and different length.

## The rubrics only test what the prompt rules say

- **What:** The three rubrics mirror `prompts/fit_analysis/rules.md` and
  `prompts/security/defensive_rules.md`. Both "no numeric score" and "no flattery" are checked in
  both Actionability and Rule & Safety Adherence, so one violation is counted twice.
  `PASS_THRESHOLD` (0.7) is set but the report does not use it.
- **Why it matters:** Anything bad that no rule forbids (tone, missed requirements) goes unscored.
- **Fix:** Add rubrics for completeness and tone, count each rule once, and mark pass or fail in the
  report.

## The input guard fails closed

- **What:** If the guard call fails, the request is stopped ([ADR 0008](adr/0008-input-guard.md)).
- **Why it matters:** An attacker cannot win by crashing the check, but an outage of the cheap model
  also blocks legitimate users.
- **Fix:** Retry once with backoff before failing closed (the UI already shows a try-again error,
  with a **Try again** button in chat). Failing open is not an option for a security check.

## The streamed fit analysis is canary-checked only after it has been shown

- **What:** The fit analysis streams to the screen with only the image check applied live
  (`ui/app.py`, `ask_model`). The canary check runs once the stream ends and replaces only the saved
  copy (`analyse`, [ADR 0009](adr/0009-output-checks.md)). The interviewer turn and the scorecard
  are JSON, so they are checked before they are shown.
- **Why it matters:** If the system prompt leaks, the user sees the canary while the analysis
  streams. The canary is a tripwire, not a secret worth guarding, but the check is weaker than it
  sounds.
- **Fix:** Hold back a tail of the stream as long as the canary and check each chunk before it is
  drawn, as the image check already does for split image links (`neutralise_stream`).

## No temperature control

- **What:** None of the three allowed models lists `temperature` or `top_p`, so the sidebar offers
  `reasoning_effort`, `verbosity` and `max_tokens` instead ([ADR 0006](adr/0006-models-and-settings.md)).
- **Why it matters:** The course asks about temperature, and the spec's "all model settings" task is
  only partly met.
- **Fix:** Show temperature only for models that list it, and recheck the models endpoint before relying on it.
