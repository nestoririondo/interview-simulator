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

Decided in slice 1.3:

- **Roles:** instructions go in the system message. The job description and CV are untrusted, so they
  go in the user message. Alternatives: everything in system, or only the job description there.
- **Separation:** XML tags around each document. Alternative: plain headings.
- **Layout:** `prompts/<task>/system/<variant>.md`, and one `user.md` shared by all variants.

## Consequences

- Prompt changes show up as readable git diffs, and evals can refer to a prompt by file name.
- JSON braces in prompts are safe. A literal `$` has to be written as `$$`.
- Inserted values aren't expanded again: a CV that contains `$persona` stays plain text. This is
  **not** protection against prompt injection, which Phase 3 handles.
- Nothing checks placeholders ahead of time, so tests render every fit analysis variant. The loader
  also rejects unused values, which `substitute()` ignores: otherwise a template without `$cv` would
  silently drop the CV.
- Roles and tags lower the injection risk but don't prevent it. A CV that contains `</cv>` can still
  look as if it ended early (slice 3.1).
- No loops or conditionals. If prompts need them, reconsider Jinja2.
