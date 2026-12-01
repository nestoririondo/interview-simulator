# Architecture

**Status: planned.** Only the package skeleton exists. Updated as each phase lands, with a diagram in
Phase 5.

A single-page Streamlit app takes a job description and a CV. Input is validated and checked by a
guard before any main call to the model. The app sends the full message list to OpenRouter every
turn, because the API is stateless, and validates structured responses with Pydantic.

| Module | Responsibility | Phase |
|---|---|---|
| `app.py` | Streamlit entry point | 1 |
| `interview_sim/llm` | OpenRouter client, cost tracking | 0, 4 |
| `interview_sim/prompts` | Loads system prompts from `prompts/*.md` | 1 |
| `interview_sim/ui` | Streamlit components | 1 |
| `interview_sim/domain` | Pydantic models | 2 |
| `interview_sim/security` | Input validation, guard, output checks | 1, 3 |
| `evals` | DeepEval tests and datasets | 4 |
