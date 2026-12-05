# Architecture

**Status:** final for the project review, 2026-12-05. The request flow diagram is in the README,
under [How it works](../README.md#how-it-works). This page keeps the module map and the calls each
stage makes.

A single-page Streamlit app takes a job description and a CV. Input is validated and checked by a
guard before any main call to the model. The app sends the full message list to OpenRouter every
turn, because the API is stateless, and validates structured responses with Pydantic.

## Modules

Code in `src/interview_sim/` is split so that only `ui` knows about Streamlit and only `llm` talks
to the API. `domain` holds the rules and has no model or UI code.

| Module | Responsibility | Phase |
|---|---|---|
| `config.py` | Settings and secrets from `.env` (API key, canary) | 0, 3 |
| `llm/client.py` | OpenRouter client via the `openai` SDK: plain, streamed and structured calls, usage and cost of each reply | 0, 1, 2 |
| `llm/costs.py` | Cost per call and per session, from the cost OpenRouter returns | 4 |
| `prompts/loader.py` | Reads `prompts/*.md` and fills in placeholders | 1 |
| `prompts/fit_analysis.py`, `interview.py`, `scorecard.py` | Build the message list for each call | 1, 2, 4 |
| `domain/documents.py` | JD and CV with length validation | 1 |
| `domain/interview.py` | Personas, difficulties, the interviewer turn model, the question cap | 2 |
| `domain/scorecard.py` | The scorecard model | 2 |
| `domain/samples.py` | Synthetic sample documents | 1 |
| `security/delimiters.py` | XML tags around untrusted text, escaped so it cannot close them | 3 |
| `security/guard.py` | Cheap classifier call before the main call (ADR 0008) | 3 |
| `security/output.py` | Canary check and markdown image neutraliser (ADR 0009) | 3 |
| `security/attacks.py`, `attack_log.py` | Attack catalogue and its live runner | 3 |
| `ui/app.py` | The Streamlit page: stages, developer sidebar, session state | 1–4 |

Outside the package:

| Folder | Responsibility | Phase |
|---|---|---|
| `prompts/` | Versioned prompt files (ADR 0004) | 1–4 |
| `evals/` | DeepEval dataset, G-Eval rubrics, judge adapter, runner, results (ADR 0010) | 4 |
| `scripts/` | Live scripts that cost money: raw and SDK calls, attack run, eval run | 0, 3, 4 |
| `tests/` | Unit tests, never calling the real API | all |

## Calls per stage

| Stage | Call | Model | Output |
|---|---|---|---|
| Setup | Guard on the JD and CV | Luna, low effort, pinned | JSON verdict |
| Setup | Fit analysis | Sidebar model | Streamed text |
| Interview | Guard on each answer | Luna, low effort, pinned | JSON verdict |
| Interview | Interviewer turn | Sidebar model | JSON `InterviewerTurn` |
| Scorecard | Assessment of the transcript, in a new conversation | Sidebar model | JSON `Scorecard` |

Every reply goes through the output checks before it is shown or saved. The streamed fit analysis is
the exception: images are neutralised live, but the canary is checked only when the stream ends
(see [limitations](limitations.md)).

## State

Streamlit reruns the whole script on every interaction, so everything that must survive lives in
`st.session_state`: the documents, the analysis, the chat history, the kind of each interviewer
turn, the scorecard and the cost ledger. The question cap is counted from the turn kinds in code,
not left to the prompt (ADR 0007).
