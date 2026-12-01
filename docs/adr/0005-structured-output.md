# 0005. Structured output with JSON schema and Pydantic

**Status:** accepted, 2026-12-01

## Context

The scorecard, and later the fit analysis, must be data the UI can render. A model asked for JSON in
plain text can return broken JSON or leave out fields.

## Options

- Ask for JSON in the prompt only.
- Send a JSON schema in `response_format`, so the provider constrains the output.
- Validate the response with Pydantic, or with dataclasses and manual parsing.
- On failure: retry automatically, or show an error and let the user try again.

## Decision

Send a JSON schema generated from a Pydantic model, then validate the response with the same model.
If validation fails, show a clear error and a "Try again" button. No automatic retry.

## Consequences

- One model defines the schema, the validation and the Python type, like Zod with `z.infer`.
- Validation is still needed: a response can be cut off by `max_tokens`, or be a refusal.
- A valid shape doesn't mean good content. Quality is measured in Phase 4.
- Automatic retry was dropped as extra code, cost and waiting for a case that should be rare. It is
  a possible improvement if failures turn out to be common.
- Partial JSON is hard to render while it streams, so slice 2.6 has to decide how the fit analysis
  is displayed.
