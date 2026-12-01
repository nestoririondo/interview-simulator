# Architecture

**Status: in progress.** Built so far: the OpenRouter client, the JD and CV form, and the prompt
loader. The rest is planned. Updated as each phase lands, with a diagram in Phase 5.

A single-page Streamlit app takes a job description and a CV. Input is validated and checked by a
guard before any main call to the model. The app sends the full message list to OpenRouter every
turn, because the API is stateless, and validates structured responses with Pydantic.

| Module | Responsibility | Phase |
|---|---|---|
| `interview_sim/llm` | OpenRouter client, cost tracking | 0, 4 |
| `interview_sim/prompts` | Loads system prompts from `prompts/*.md` | 1 |
| `interview_sim/ui` | Streamlit page (`app.py`), the only module that imports Streamlit | 1 |
| `interview_sim/domain` | JD and CV with validation, later Pydantic models | 1, 2 |
| `interview_sim/security` | Guard, output checks | 3 |
| `evals` | DeepEval tests and datasets | 4 |
