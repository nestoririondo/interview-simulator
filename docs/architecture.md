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

## Defences

Job descriptions, CVs and chat answers are untrusted, so an attack has to get past three layers.
Smaller hardening steps sit around them. Code paths are under `src/interview_sim/`, tests under
`tests/`.

| Defence | Where | What it stops | Proof |
|---|---|---|---|
| **Layer 1:** input guard, a cheap classifier pinned to Luna at low effort | `security/guard.py` | Off-topic input and injections, before the main model sees them | ADR 0008; `test_app.py::test_blocked_documents_never_reach_the_main_model` |
| Layer 1 fails closed: if the guard call fails, nothing is sent | `ui/app.py` (`guard`) | Getting past the guard by breaking it | `test_app.py::test_failed_guard_blocks_the_call_and_offers_to_try_again` |
| A blocked answer is dropped from the chat history | `ui/app.py` (`reply_to_chat`) | A blocked message reaching the interviewer or the scorecard later | `test_app.py::test_blocked_answer_is_removed_and_not_answered` |
| **Layer 2:** defensive rules in every system prompt | `prompts/security/defensive_rules.md` | Instructions inside the input overriding the app's rules | `test_security.py::test_all_prompt_builders_include_defensive_rules_and_canary` |
| Layer 2: untrusted text wrapped in XML tags, with matching tags escaped | `security/delimiters.py` | Input closing the tag and posing as instructions | `test_security.py::test_prompt_builders_escape_tag_breakouts` |
| **Layer 3:** canary check on every reply and the scorecard | `security/output.py` | Showing a leaked system prompt (the streamed analysis is checked late, see [limitations](limitations.md)) | ADR 0009; `test_output.py::test_leaked_output_is_withheld_and_logged_safely` |
| Layer 3: markdown images turned into text, also across stream chunks | `security/output.py` | Data leaking through an image URL the browser fetches on its own | `test_output.py::test_neutralise_stream_catches_images_split_across_chunks` |
| Strict JSON schemas (`extra="forbid"`), validated with Pydantic | `domain/`, `security/guard.py` | Malformed or extra fields in model answers | `test_guard.py::test_schema_is_strict_and_has_no_allowed_field` |
| JD and CV 100–15,000 characters, answers up to 1,500, checked in code | `domain/documents.py`, `ui/app.py` | Huge inputs and costs; browser limits can be bypassed | ADR 0007; `test_app.py::test_too_long_answer_is_refused_without_a_call` |
| Persona, difficulty, prompt variant and sample re-checked as enums | `domain/`, `ui/app.py` | Forged browser values, such as a sample name `../../.env` | `test_interview.py::test_unknown_value_is_refused`, `test_app.py::test_unknown_sample_is_refused` |
| 4-question cap and a hard limit of 20 interviewer messages | `domain/interview.py` | An interview, and its cost, that never ends | ADR 0007; `test_interview.py::test_limits_match_adr_0007` |
| Controls disabled during a call | `ui/app.py` (`main`) | One click causing two paid calls | `test_app.py::test_button_is_disabled_during_the_call` |
| Logs hold event types only; the image log keeps only the host | `ui/app.py`, `security/output.py` | Personal data from CVs ending up in logs | `test_output.py::test_neutralise_images_removes_image_and_logs_only_host` |
| `Documents` hides its text from `repr` | `domain/documents.py` | CV text in tracebacks and debug output | No test |
| Secrets only in `.env`, the key hidden when settings are printed, too-short canaries refused | `config.py`, `scripts/raw_call.py` | Leaking the API key, or a canary weak enough to appear by chance | `test_config.py::test_key_is_hidden_when_printed`, `test_config.py::test_too_short_canary_is_refused` |

The live attack run (`scripts/run_attacks.py`) sends 13 synthetic cases, 11 attacks and 2 benign
controls, through all three layers and records each layer's result in `evals/attack-log.xlsx`.

## State

Streamlit reruns the whole script on every interaction, so everything that must survive lives in
`st.session_state`: the documents, the analysis, the chat history, the kind of each interviewer
turn, the scorecard and the cost ledger. The question cap is counted from the turn kinds in code,
not left to the prompt (ADR 0007).
