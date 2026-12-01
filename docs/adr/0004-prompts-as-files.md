# 0004. Prompts as versioned files

**Status:** accepted, 2026-12-01

## Context

We will compare at least five system prompts. They contain placeholders (CV, job description,
persona) and sometimes JSON examples.

## Options

- **Storage:** inline strings, files in the repo, or a database.
- **Placeholders:** `str.format` (`{cv}`), `string.Template` (`$cv`), or Jinja2.

## Decision

Markdown files in `prompts/`, filled in with `string.Template`.

## Consequences

- Prompt changes show up as readable git diffs, and evals can refer to a prompt by file name.
- JSON braces in prompts are safe. A literal `$` has to be written as `$$`.
- Inserted values aren't expanded again: a CV that contains `$persona` stays plain text. This is
  **not** protection against prompt injection, which Phase 3 handles.
- Nothing checks placeholders ahead of time. `substitute()` raises an error for a missing value, so
  tests should render every prompt.
- No loops or conditionals. If prompts need them, reconsider Jinja2.
