# Roadmap

Budget: about 10 hours, then a project review. Phases after the current one are **draft slices**,
refined when that phase starts.

## Phase 0: Foundations (1.5h)

- [x] 0.1 Project skeleton: uv, ruff, pytest, package, smoke test
- [x] 0.2 Working agreement, roadmap, learning log, architecture stub
- [x] 0.3 ADRs 0001–0006: tooling, Streamlit, OpenRouter via the `openai` SDK, prompts as files,
      Pydantic, model and settings
- [x] 0.4 Typed config and secrets from `.env`, plus Pyright in basic mode
- [x] 0.5 Raw `httpx` call showing the request and response, plus a temperature test
- [x] 0.6 The same call via the `openai` SDK

## Phase 1: Fit analysis (1.5h)

- [x] 1.1 Streamlit hello page, explaining reruns and `st.session_state`
- [x] 1.2 JD and CV form with input validation (empty, length)
- [x] 1.3 First system prompt file and loader
- [x] 1.4 Streamed fit analysis: key requirements, strengths, gaps
- [x] 1.5 Sample JDs and CVs (made up: strong, partial and poor match), loaded from a dropdown
- [x] 1.6 Developer sidebar: model, reasoning effort, max tokens, verbosity

## Phase 2: Mock interview chat (2h)

- [x] 2.1 ADR on chat history: stateless API, turn cap, whether to trim
- [x] 2.2 Message history in `session_state` and chat UI
- [x] 2.3 Interviewer prompt: persona (friendly, blunt, unhinged) and difficulty (easy, tough, sadistic)
- [x] 2.4 One question at a time, follow-ups, end of interview
- [x] 2.5 Minimal scorecard as validated JSON after the goodbye: overall score, verdict, strengths
      and improvements
- ~~2.6 Fit analysis as JSON~~: dropped on 2026-12-03. The interviewer turn and the scorecard are
  already two JSON outputs, and the fit analysis stays streamed text. Possible extra in Phase 5.

## Phase 3: Security (1.5h)

- [x] 3.1 Defensive system prompt, XML delimiters around untrusted input, refusal behaviour
- [x] 3.2 Cheap guard/classifier call before the main call, with an ADR
- [x] 3.3a Output checks: canary from the environment, checked on every reply (ADR 0009)
- [x] 3.3b Output checks: markdown image neutraliser, including across stream chunks (ADR 0009)
- [x] 3.4 Attack list as test cases: off-topic, direct injection, injection inside a JD or CV
- [x] 3.5 Attack log exported to Excel

## Phase 4: Prompt lab and evals (2h)

- [x] 4.1 Five variants of the fit analysis system prompt as files (zero-shot, few-shot,
      chain-of-thought, role/persona, structured output) and a selector in the dev sidebar. All
      variants share one user message, so only the system prompt changes.
- [x] 4.2 Cost per call and per session, from OpenRouter pricing
- [x] 4.3 DeepEval setup with a judge model via OpenRouter, with an ADR on the choice of judge
- [x] 4.4 Dataset (synthetic JD/CV pairs and attacks) and G-Eval metrics
- [x] 4.5 Results table comparing the variants

## Phase 5: Review prep (1.5h)

- [x] 5.1 `README.md`: what the app does, quick start, layout, dev commands, eval table, links.
      Written for the course reviewer, and clear enough for a stranger to run it.
- [x] 5.2 Architecture diagram and finalised ADRs. One Mermaid diagram, kept only in the README
      under "How it works". `docs/architecture.md` keeps the module table and links to it.
- [x] 5.3 Known weaknesses and possible improvements. Full list in `docs/limitations.md` (why each
      matters, how to fix it). The top 4–5 go in the README as one-liners, worded like the headings.
- [ ] 5.4 Scripted demo: happy path, off-topic, injection. Script in `docs/demo.md`, one line and a
      link in the README.

## Course requirements

| Requirement | Phase |
|---|---|
| Interview prep idea researched and chosen | 0 |
| Front end in Streamlit, single page | 1 |
| OpenRouter call with an allowed model | 0, 1 |
| Five system prompts with different techniques, compared | 4 |
| Defensive prompt, demoable off-topic and injection attempts | 3 |

## Optional tasks targeted

Full marks need at least 2 medium and 1 hard.

| Task | Level | Phase |
|---|---|---|
| Difficulty levels (easy 4) and personas (easy 7) | Easy | 2 |
| Input validation and LLM checks (easy 3) | Easy | 1, 3 |
| Model settings as sliders/fields (medium 1) | Medium | 1 |
| Two structured JSON outputs: interviewer turn and scorecard (medium 2) | Medium | 2 |
| Cost of the prompt (medium 3) | Medium | 4 |
| Choice of LLMs from OpenAI and Anthropic (medium 7) | Medium | 1 |
| Jailbreak experiment in Excel (medium 5) | Medium | 3 |
| Security guard, dev settings kept separate (medium 9) | Medium | 1, 3 |
| Full chatbot (hard 1) | Hard | 2 |
| LLM-as-a-judge evaluation (hard 5) | Hard | 4 |

Not claimed: job description input (medium 6). The spec labels it RAG, and we paste the text straight
into the prompt instead.

Not claimed: tune a model setting and compare outputs (easy 8). Dropped on 2026-12-05 in slice 5.3,
because no comparison was recorded. The prompt comparison varies the system prompt, not a setting.
