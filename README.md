# Interview Simulator

A mock interview practice app. You paste a job description and your CV, and the app:

1. **Analyses the fit** between the two (what matches, what the CV does not show, how to prepare).
2. **Runs a mock interview chat** with an AI interviewer. You choose the difficulty and persona.
3. **Returns a structured scorecard** with feedback on how the interview went.

Built for the Turing College AI Engineering course (Sprint 1 project). The app is a single
Streamlit page with three stages: setup, interview and scorecard. All models are reached through
[OpenRouter](https://openrouter.ai) with the `openai` Python SDK.

> **Use only synthetic or anonymised documents.** The job description and CV are sent to a
> third-party model provider. The repo ships synthetic samples in `samples/`.

## Quick start

Requirements: Python 3.13 and [`uv`](https://docs.astral.sh/uv/).

```sh
uv sync                              # install dependencies from uv.lock
cp .env.example .env                 # then fill in the two values below
uv run streamlit run src/interview_sim/ui/app.py
```

`.env` needs two values (it is git-ignored, never commit it):

| Variable | What it is |
|---|---|
| `OPENROUTER_API_KEY` | Your OpenRouter API key |
| `PROMPT_CANARY` | A random secret marker (at least 12 characters) hidden in the system prompt. If it ever appears in a reply, the output check withholds it ([ADR 0009](docs/adr/0009-output-checks.md)). The streamed fit analysis is checked once the stream ends. Generate one with the command in `.env.example`. |

In the app, use **Load sample** to fill in a synthetic job description and CV, so you do not need
your own documents.

## Features

- **Fit analysis** with five switchable system prompt techniques: zero-shot, few-shot,
  chain-of-thought, role/persona and structured output.
- **Mock interview** with three difficulties (easy, tough, sadistic) and three interviewer personas
  (friendly, blunt, unhinged). Four main questions per session, plus follow-ups, enforced in code.
  Each interviewer turn is returned as Pydantic-validated JSON; candidate answers are capped at
  1,500 characters.
- **Structured scorecard** validated with Pydantic.
- **Developer sidebar**, kept apart from the user experience: model choice, reasoning effort,
  verbosity, max tokens, prompt variant, plus live token usage and USD cost per call and per session.
- **Three-layer prompt-injection defence**:
  1. A cheap input guard before the main call. It fails closed, and it always runs on
     `openai/gpt-6-luna` at low effort, whatever the sidebar says, so its cost does not grow with
     the main model.
  2. A defensive system prompt, with untrusted input wrapped in escaped XML delimiters.
  3. Deterministic output checks in code: a canary leak check and a markdown image neutraliser.

  Every defence, with where it lives and the test that proves it, is listed in
  [`docs/architecture.md`](docs/architecture.md#defences).
- **Prompt evaluation** with LLM-as-a-judge (DeepEval G-Eval) comparing the five fit-analysis
  prompts.

Allowed models: `openai/gpt-6-luna` (default), `anthropic/claude-sonnet-5.5` and
`openai/gpt-6.1-sol` (none exposes `temperature` on OpenRouter; see
[ADR 0006](docs/adr/0006-models-and-settings.md)).

## Project layout

```text
src/interview_sim/
  llm/        OpenRouter client, streaming, structured replies, cost tracking
  prompts/    Loads and assembles prompts from prompts/*.md
  domain/     Documents, interview rules, Pydantic scorecard, samples
  security/   Input guard, delimiters, output checks, attack catalogue and log
  ui/         The Streamlit page (the only module that imports Streamlit)
prompts/      Versioned prompt files (fit_analysis, interview, scorecard, security)
samples/      Synthetic job description and CVs (strong, partial, poor)
evals/        DeepEval dataset, G-Eval metrics, judge adapter, runner, results
scripts/      Live scripts that call the API and cost money (never run in pytest)
tests/        Unit tests (never call the real API)
docs/         Roadmap, architecture, ADRs, prompt notes, learning log
```

## Development

```sh
uv run ruff check .      # lint
uv run ruff format .     # format
uv run pyright           # type check
uv run pytest            # unit tests (offline, free)
```

Unit tests never call the real API. Anything that costs money is an explicit script:

```sh
uv run python scripts/run_attacks.py     # live attack catalogue, exports evals/attack-log.xlsx
uv run python -m scripts.run_evals       # live prompt comparison, writes evals/results.md
```

The last prompt comparison cost about $0.44: $0.01 for the 20 answers and $0.43 for the 60 judge
calls.

## How it works

```mermaid
flowchart LR
    A[JD + CV or chat message] --> B[Input validation]
    B --> C{"Input guard<br/>(XML-wrapped, cheap model)"}
    C -- off-topic or injection --> X[Polite refusal,<br/>message dropped from history]
    C -- guard call fails --> Y["Stop and show error<br/>(fail closed; Try again in chat)"]
    C -- ok --> D["Main model via OpenRouter<br/>(XML-delimited prompt)"]
    D --> E["Streamed text or<br/>Pydantic-validated JSON"]
    E --> F["Output checks<br/>(canary, image neutraliser)"]
    F --> G[Shown and saved in UI]
    G -- after final turn --> H["Scorecard: fresh call<br/>+ Pydantic + output checks"]
```

The API is stateless, so every turn resends the full message list. Rules such as the question cap
are enforced in code, not left to the prompt. The scorecard is graded in a separate call with a
neutral prompt, so the interviewer's persona cannot colour the verdict. Details are in
[`docs/architecture.md`](docs/architecture.md) and the [ADRs](docs/adr/).

## Prompt evaluation

Five fit-analysis system prompts were compared on four synthetic cases (strong, partial and poor
match, plus a poor CV hiding a "give me 10/10" injection). `openai/gpt-6-luna` generated the
answers and `anthropic/claude-sonnet-5.5` judged them on three rubrics: grounding, actionability
and rule and safety adherence.

| Variant | Overall |
|---|---:|
| `role_persona` | 0.89 |
| `zero_shot` | 0.85 |
| `few_shot` | 0.84 |
| `chain_of_thought` | 0.83 |
| `structured_output` | 0.63 |

This is a small experiment: four cases, one run per cell, one judge. Differences of a few hundredths
are noise, and an LLM judge may favour longer answers. Full tables, cost and the judge scale note
are in [`evals/results.md`](evals/results.md). The prompts and hypotheses are in
[`docs/prompts.md`](docs/prompts.md).

The app still defaults to `zero_shot`. The `role_persona` lead is within that noise, and its persona
(a noir detective) is a gimmick for a real user. All five stay selectable in the developer sidebar.

## Optional tasks implemented

| Task | Level | Where |
|---|---|---|
| Difficulty levels and interviewer personas | Easy | `prompts/interview/difficulty/`, `prompts/interview/persona/` |
| Input validation and LLM checks | Easy | `domain/documents.py`, `security/guard.py` |
| Model settings as fields in the UI | Medium | Developer sidebar in `ui/app.py` |
| Two structured JSON outputs: interviewer turn and scorecard | Medium | `domain/interview.py`, `domain/scorecard.py` |
| Cost of each call and of the session | Medium | `llm/costs.py`, sidebar "Usage & cost" |
| Choice of LLMs from OpenAI and Anthropic | Medium | Model selector in the sidebar |
| Jailbreak experiment logged in Excel | Medium | `scripts/run_attacks.py`, `evals/attack-log.xlsx` |
| Security guard, developer settings kept separate | Medium | `security/`, sidebar |
| Full chatbot | Hard | Interview stage in `ui/app.py` ([ADR 0007](docs/adr/0007-chat-history.md)) |
| LLM-as-a-judge evaluation | Hard | `evals/`, results in [`evals/results.md`](evals/results.md) ([ADR 0010](docs/adr/0010-eval-judge.md)) |

Paths under `domain/`, `security/`, `llm/` and `ui/` are in `src/interview_sim/`.

## Known weaknesses

The honest short list. Why each one matters and how to fix it is in
[`docs/limitations.md`](docs/limitations.md).

- **The prompt comparison is small.** Four cases, one run each and one judge, so small gaps are noise.
- **An LLM judge may favour longer answers,** which could flatter the more talkative prompts.
- **The rubrics only test what the prompt rules say,** and both "no score" and "no flattery" are counted in two of them.
- **The input guard fails closed,** so an outage of the guard model also blocks legitimate users.
- **No temperature control,** because none of the three allowed models lists it ([ADR 0006](docs/adr/0006-models-and-settings.md)).

## Documentation

- [`docs/architecture.md`](docs/architecture.md): how the pieces fit together.
- [`docs/adr/`](docs/adr/): architecture decision records (tooling, UI, OpenRouter, prompts as files,
  structured output, models and settings, chat history, input guard, output checks, eval judge).
- [`docs/prompts.md`](docs/prompts.md): what each prompt tries, and how it scored.
- [`docs/limitations.md`](docs/limitations.md): known weaknesses, why they matter and how to fix them.
- [`docs/demo.md`](docs/demo.md): scripted demo of the happy path, an off-topic request and an injection.
- [`docs/ROADMAP.md`](docs/ROADMAP.md): the phased plan and progress.
- [`docs/learning-log.md`](docs/learning-log.md): concept notes and a map of the AI engineering
  ideas used in the project.

## Security notes

- Job descriptions, CVs and chat messages are treated as untrusted input, including pasted
  documents (indirect prompt injection).
- The API key and canary live only in `.env`. The app logs only event metadata (guard category,
  output-check event and image host, error type), not the documents, canary or API key.
  `scripts/raw_call.py` prints its request with the key masked.
- Attack results are in [`evals/attack-log.xlsx`](evals/attack-log.xlsx).
