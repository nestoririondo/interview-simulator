# 0002. Streamlit for the UI

**Status:** accepted, 2026-12-01

## Context

The spec allows Streamlit (Python) or Next.js, and asks for a single-page website. I know
React well and have never built a frontend in Python.

## Options

- **Next.js:** familiar, with full control of the UI. I would learn little Python.
- **Streamlit:** recommended by the course, everything in Python, chat components included.

## Decision

Streamlit, as a single page with three stages: setup, interview, scorecard. Developer settings go in
a separate sidebar section.

## Consequences

- One language for the UI, the model calls and the evals, and no separate API layer to build.
- The script reruns from top to bottom on each interaction, so anything that must survive a rerun
  goes in `st.session_state`. This is the biggest shift from React.
- Less control over layout, styling and interaction than React.
- Business logic stays out of UI code, so it can be tested without Streamlit. Only `ui` may import
  Streamlit: `llm`, `prompts`, `domain` and `security` never do. The UI could then be replaced, for
  example by FastAPI and Next.js, without rewriting the core.
- Streamlit is less useful on my CV than React or FastAPI. I accept that, because the learning goal
  is Python and LLM engineering, and I only need a small part of Streamlit.
