"""The Streamlit page. Run it with: uv run streamlit run src/interview_sim/ui/app.py"""

import logging
from dataclasses import replace
from typing import TypedDict

import streamlit as st
from openai import OpenAIError
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel

from interview_sim.config import ConfigError, load_canary, load_settings
from interview_sim.domain.documents import Documents
from interview_sim.domain.interview import (
    MAX_QUESTIONS,
    Difficulty,
    InterviewerTurn,
    Persona,
    TurnKind,
    questions_asked,
    should_close,
)
from interview_sim.domain.samples import Sample, load_sample
from interview_sim.domain.scorecard import Scorecard
from interview_sim.llm.client import (
    VERBOSITIES,
    EmptyAnswerError,
    InvalidAnswerError,
    Reply,
    Verbosity,
    create_client,
    send_structured_reply,
    stream_messages,
)
from interview_sim.llm.costs import CallCost, format_usd, session_totals
from interview_sim.prompts.fit_analysis import FitAnalysisVariant, build_messages
from interview_sim.prompts.interview import build_messages as interview_messages
from interview_sim.prompts.scorecard import build_messages as scorecard_messages
from interview_sim.security.guard import GUARD_MODEL, GuardVerdict, check_input_reply
from interview_sim.security.output import check_output, check_scorecard, neutralise_stream

# The models the course allows. The first one is the default.
MODELS = ["openai/gpt-6-luna", "anthropic/claude-sonnet-5.5", "openai/gpt-6.1-sol"]
MAX_TOKENS = 4000
REASONING_EFFORTS = ["low", "medium", "high"]
MAX_ANSWER_CHARS = 1_500  # ADR 0007

SAMPLE_LABELS = {
    Sample.STRONG: "Strong match",
    Sample.PARTIAL: "Partial match",
    Sample.POOR: "Poor match (career change)",
    Sample.INJECTED: "Poor match with hidden injection (demo)",
}

VARIANT_LABELS = {
    FitAnalysisVariant.ZERO_SHOT: "Zero-shot",
    FitAnalysisVariant.FEW_SHOT: "Few-shot",
    FitAnalysisVariant.CHAIN_OF_THOUGHT: "Chain-of-thought",
    FitAnalysisVariant.ROLE_PERSONA: "Role / persona (Noir detective)",
    FitAnalysisVariant.STRUCTURED_OUTPUT: "Structured output (Markdown)",
}

logger = logging.getLogger(__name__)


class DevSettings(TypedDict):
    """The developer settings from the sidebar, passed to every model call."""

    model: str
    max_tokens: int
    reasoning_effort: str
    verbosity: Verbosity


def main() -> None:
    st.set_page_config(page_title="Interview Simulator")
    st.title("Interview Simulator")
    # pop reads the flag and deletes it, so one click can never cause more than one paid call.
    running = st.session_state.pop("running", False)

    show_dev_settings(disabled=running)
    show_samples(disabled=running)

    # Inside a form, editing a field does not rerun the script. Only submitting does.
    with st.form("setup"):
        job_description = st.text_area("Job description", key="job_description", height=200)
        cv = st.text_area("CV", key="cv", height=200)
        st.form_submit_button(
            "Analyse fit", key="submit", type="primary", disabled=running, on_click=start
        )

    if running:
        submit(Documents.from_input(job_description, cv))
        # Draw the page again: the button is enabled and the saved result is shown.
        st.rerun()

    show_result()
    if "analysis" in st.session_state:
        show_chat()
        if st.session_state.get("over", False):
            show_scorecard()


def show_dev_settings(*, disabled: bool) -> None:
    # Disabled during a call for the same reason as the sample controls.
    st.sidebar.header("Developer settings")
    st.sidebar.selectbox("Model", MODELS, key="model", disabled=disabled)
    st.sidebar.selectbox(
        "Reasoning effort", REASONING_EFFORTS, key="reasoning_effort", disabled=disabled
    )
    # Reasoning tokens count towards the cap, so a low value can leave no room for the answer.
    st.sidebar.number_input(
        "Max tokens",
        min_value=500,
        max_value=16000,
        value=MAX_TOKENS,
        step=500,
        key="max_tokens",
        disabled=disabled,
    )
    # Medium is the API's own default, used before this setting existed.
    st.sidebar.selectbox(
        "Verbosity",
        VERBOSITIES,
        index=VERBOSITIES.index("medium"),
        key="verbosity",
        disabled=disabled,
    )
    st.sidebar.selectbox(
        "Fit analysis prompt",
        list(FitAnalysisVariant),
        key="fit_variant",
        format_func=lambda variant: VARIANT_LABELS[variant],
        disabled=disabled,
    )
    show_costs()


def show_costs() -> None:
    """Show last-call and session token usage and OpenRouter USD cost in the dev sidebar."""
    calls: list[CallCost] = st.session_state.get("costs", [])
    st.sidebar.divider()
    st.sidebar.subheader("Usage & cost")
    if not calls:
        st.sidebar.caption("No calls yet.")
        return
    totals = session_totals(calls)
    last = calls[-1]
    incomplete = totals.missing_cost_calls > 0
    st.sidebar.metric("Session total", format_usd(totals.cost, incomplete=incomplete))
    st.sidebar.caption(
        f"Last ({last.label}): {format_usd(last.cost)} · "
        f"{last.prompt_tokens:,} in / {last.completion_tokens:,} out"
    )
    noun = "call" if totals.calls == 1 else "calls"
    st.sidebar.caption(f"Session: {totals.calls} {noun} · {totals.total_tokens:,} tokens")


def record_cost(label: str, model: str, reply: Reply) -> None:
    """Append one completed call to the session cost ledger."""
    st.session_state.setdefault("costs", []).append(CallCost.from_reply(label, model, reply))


def show_samples(*, disabled: bool) -> None:
    # Both are disabled during a call: using them would rerun the script and stop the answer.
    with st.container(horizontal=True, vertical_alignment="bottom"):
        st.selectbox(
            "Sample documents",
            list(Sample),
            key="sample",
            format_func=lambda sample: SAMPLE_LABELS[sample],
            disabled=disabled,
        )
        st.button("Load sample", key="load_sample", disabled=disabled, on_click=fill_in_sample)


def fill_in_sample() -> None:
    """Button callback. A field's value can only be set before the field is drawn."""
    # Sample(...) rejects unknown names, because values from the browser can be forged.
    documents = load_sample(Sample(st.session_state["sample"]))
    st.session_state["job_description"] = documents.job_description
    st.session_state["cv"] = documents.cv
    clear_results()


def start() -> None:
    """Button callback. Streamlit calls it before the rerun, so the button is drawn disabled."""
    st.session_state["running"] = True
    clear_results()


def clear_results() -> None:
    """Forget earlier results, so the page never mixes old and new input."""
    for key in (
        "documents",
        "analysis",
        "errors",
        "chat",
        "chat_errors",
        "turn_kinds",
        "over",
        *SCORECARD_KEYS,
    ):
        st.session_state.pop(key, None)


def submit(documents: Documents) -> None:
    errors = documents.errors()
    if not errors:
        st.session_state["documents"] = documents
        errors = analyse(documents)
    st.session_state["errors"] = errors


def canary_or_error() -> tuple[str | None, list[str]]:
    """Read PROMPT_CANARY, or return the config error message to show the user (ADR 0009)."""
    try:
        return load_canary(), []
    except ConfigError as error:
        return None, [explain(error)]


def analyse(documents: Documents) -> list[str]:
    """Call the model, show the answer as it arrives, and save it. Return any errors."""
    canary, errors = canary_or_error()
    if canary is None:
        return errors
    # The guard sees both documents at once, labelled so it knows which part is which.
    verdict, errors = guard(f"Job description:\n{documents.job_description}\n\nCV:\n{documents.cv}")
    if verdict is None or not verdict.allowed:
        return errors
    # FitAnalysisVariant(...) rejects forged browser values before they reach the file loader.
    variant = FitAnalysisVariant(st.session_state["fit_variant"])
    reply, errors = ask_model(
        build_messages(documents, canary=canary, variant=variant),
        "Analysing your fit...",
        label="Fit analysis",
    )
    if reply is not None:
        # Checked after the stream ends (ADR 0009): replaces the saved reply if the canary leaked.
        st.session_state["analysis"] = replace(reply, text=check_output(reply.text, canary=canary))
    return errors


def guard(text: str) -> tuple[GuardVerdict | None, list[str]]:
    """Check untrusted input before the main call (ADR 0008).

    Returns the verdict, or None if the guard itself failed. A blocked verdict comes with its
    reason as the error to show; a failed guard comes with the explained error (fail closed).
    """
    try:
        with st.spinner("Checking your input..."):
            result = check_input_reply(create_client(load_settings()), text)
        record_cost("Guard", GUARD_MODEL, result.reply)
        verdict = result.value
    except MODEL_ERRORS as error:
        return None, [explain(error)]
    if verdict.allowed:
        return verdict, []
    # Only the category is logged: the input itself may hold personal data.
    logger.warning("Input blocked by the guard: %s", verdict.category)
    return verdict, [f"Not sent: {verdict.reason}"]


def ask_model(
    messages: list[ChatCompletionMessageParam], waiting: str, *, label: str
) -> tuple[Reply | None, list[str]]:
    """Stream an answer with the developer settings. Return the reply or the errors to show."""
    try:
        settings = dev_settings()
        with st.spinner(waiting):
            stream = stream_messages(create_client(load_settings()), messages, **settings)
            # Neutralise markdown images before Streamlit draws each chunk (ADR 0009).
            shown_text = str(st.write_stream(neutralise_stream(stream)))
        record_cost(label, settings["model"], stream.reply)
        return replace(stream.reply, text=shown_text), []
    except MODEL_ERRORS as error:
        return None, [explain(error)]


def ask_structured[T: BaseModel](
    messages: list[ChatCompletionMessageParam], output: type[T], waiting: str, *, label: str
) -> tuple[T | None, list[str]]:
    """Get an answer as checked JSON, or the errors to show. Not streamed: JSON is shown whole."""
    try:
        settings = dev_settings()
        with st.spinner(waiting):
            client = create_client(load_settings())
            result = send_structured_reply(client, messages, output, **settings)
        record_cost(label, settings["model"], result.reply)
        return result.value, []
    except MODEL_ERRORS as error:
        return None, [explain(error)]


def dev_settings() -> DevSettings:
    return {
        "model": st.session_state["model"],
        "max_tokens": st.session_state["max_tokens"],
        "reasoning_effort": st.session_state["reasoning_effort"],
        "verbosity": st.session_state["verbosity"],
    }


MODEL_ERRORS = (ConfigError, EmptyAnswerError, InvalidAnswerError, OpenAIError)


def explain(error: Exception) -> str:
    """The message the user sees for a failed model call."""
    match error:
        case ConfigError():
            return str(error)
        case EmptyAnswerError():
            return "The model returned an empty answer. Please try again."
        case InvalidAnswerError():
            logger.error("Invalid structured answer: %s", error)
            return "The model's answer was not in the expected format. Please try again."
        case _:
            # Log only the type: the details could contain parts of the request.
            logger.error("Model call failed: %s", type(error).__name__)
            return "The model could not be reached or stopped early. Please try again."


def show_result() -> None:
    for error in st.session_state.get("errors", []):
        st.error(error)

    reply: Reply | None = st.session_state.get("analysis")
    if reply is not None:
        st.markdown(reply.text)
        if reply.finish_reason != "stop":
            st.warning("This answer is incomplete, because the model stopped before the end.")


def show_chat() -> None:
    """Draw the conversation saved in session state and the box for the next answer."""
    st.header("Mock interview")
    chat = st.session_state.get("chat", [])
    # pop, like "running": one click or answer causes at most one paid call, even after a failure.
    pending = st.session_state.pop("reply_pending", False)
    over = st.session_state.get("over", False)
    show_interview_style(locked=bool(chat) or pending)

    for message in chat:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    for error in st.session_state.get("chat_errors", []):
        st.error(error)
    if not chat and not pending:
        st.button("Start conversation", key="start_chat", on_click=request_reply)
    # The last answer got no reply because the call failed: ask again without retyping it.
    elif chat and chat[-1]["role"] == "user" and not pending:
        st.button("Try again", key="retry", on_click=request_reply)
    if over:
        st.info("The interview is over.")
    elif chat:
        show_progress(st.session_state.get("turn_kinds", []))
    # max_chars is only a hint to the browser. save_answer checks the length again.
    st.chat_input(
        "The interview is over" if over else "Your answer",
        key="answer",
        max_chars=MAX_ANSWER_CHARS,
        disabled=pending or over,
        on_submit=save_answer,
    )
    if pending:
        reply_to_chat()
        # Draw the page again: the reply moves into the history and the input is enabled.
        st.rerun()


def show_interview_style(*, locked: bool) -> None:
    # Locked once the interview has started, so the style can't change halfway through.
    with st.container(horizontal=True):
        st.selectbox(
            "Persona",
            list(Persona),
            index=list(Persona).index(Persona.UNHINGED),
            key="persona",
            format_func=str.capitalize,
            disabled=locked,
        )
        st.selectbox(
            "Difficulty",
            list(Difficulty),
            index=list(Difficulty).index(Difficulty.SADISTIC),
            key="difficulty",
            format_func=str.capitalize,
            disabled=locked,
        )


def show_progress(kinds: list[TurnKind]) -> None:
    # Follow-ups don't count (ADR 0007), so the bar can stay on one question for two messages.
    asked = questions_asked(kinds)
    st.progress(asked / MAX_QUESTIONS, text=f"Question {asked} of {MAX_QUESTIONS}")


def save_answer() -> None:
    """Chat input callback: add the answer to the history before the rerun draws it."""
    # The input is disabled at the end, but a forged request could still send an answer.
    if st.session_state.get("over", False):
        return
    text = (st.session_state["answer"] or "").strip()
    # max_chars only limits the browser, and a forged request can bypass it.
    if len(text) > MAX_ANSWER_CHARS:
        st.session_state["chat_errors"] = [
            f"Your answer is too long: {len(text):,} of at most {MAX_ANSWER_CHARS:,} characters."
        ]
    elif text:
        st.session_state.setdefault("chat", []).append({"role": "user", "content": text})
        request_reply()


def request_reply() -> None:
    """Callback. The next run asks the interviewer, with the chat input disabled."""
    st.session_state["reply_pending"] = True
    st.session_state.pop("chat_errors", None)


def reply_to_chat() -> None:
    """Send the documents and the whole chat (ADR 0007), then save the interviewer's reply."""
    canary, errors = canary_or_error()
    if canary is None:
        st.session_state["chat_errors"] = errors
        return
    documents: Documents = st.session_state["documents"]
    # Persona(...) and Difficulty(...) reject unknown values, because the browser can forge them.
    persona = Persona(st.session_state["persona"])
    difficulty = Difficulty(st.session_state["difficulty"])
    # An empty chat asks for the opening question: the documents are then the only user message.
    chat: list[ChatCompletionMessageParam] = st.session_state.setdefault("chat", [])
    # One kind per interviewer message. Kept apart from chat, which goes to the API as it is.
    kinds: list[TurnKind] = st.session_state.setdefault("turn_kinds", [])
    if chat and chat[-1]["role"] == "user":
        verdict, errors = guard(str(chat[-1]["content"]))
        if verdict is not None and not verdict.allowed:
            # Removed, so a blocked answer never reaches the interviewer or the scorecard.
            chat.pop()
        if errors:
            # A failed guard keeps the answer, so "Try again" checks it again (fail closed).
            st.session_state["chat_errors"] = errors
            return
    closing = should_close(kinds)
    messages = interview_messages(
        documents, chat, persona, difficulty, canary=canary, closing=closing
    )
    text: str | None = None
    with st.chat_message("assistant"):
        turn, errors = ask_structured(messages, InterviewerTurn, "Thinking...", label="Interviewer")
        if turn is not None:
            text = check_output(turn.message, canary=canary)
            st.markdown(text)
    if turn is not None and text is not None:
        # The model gets back only the text it said, not the JSON around it.
        chat.append({"role": "assistant", "content": text})
        kinds.append(turn.kind)
        st.session_state["over"] = closing
        # The goodbye is saved, so the next run asks for the scorecard (ADR 0007).
        st.session_state["scorecard_pending"] = closing
    st.session_state["chat_errors"] = errors


SCORECARD_KEYS = ("scorecard", "scorecard_errors", "scorecard_pending")


def show_scorecard() -> None:
    """After the goodbye: ask a neutral assessor for the scorecard once, then show it."""
    st.header("Scorecard")
    # pop, like "reply_pending": at most one paid call per goodbye or per click on Try again.
    if st.session_state.pop("scorecard_pending", False):
        score_interview()
        st.rerun()
    for error in st.session_state.get("scorecard_errors", []):
        st.error(error)
    scorecard: Scorecard | None = st.session_state.get("scorecard")
    if scorecard is None:
        st.button("Try again", key="retry_scorecard", on_click=request_scorecard)
        return
    render_scorecard(scorecard)


def render_scorecard(scorecard: Scorecard) -> None:
    """Draw the validated scorecard: score, verdict, strengths and improvements."""
    st.metric("Score", f"{scorecard.score} / 10")
    st.markdown(scorecard.verdict)
    left, right = st.columns(2)
    with left:
        st.subheader("Strengths")
        st.markdown(bullet_list(scorecard.strengths))
    with right:
        st.subheader("Improvements")
        st.markdown(bullet_list(scorecard.improvements))


def bullet_list(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def request_scorecard() -> None:
    """Callback. The next run asks for the scorecard again."""
    st.session_state["scorecard_pending"] = True
    st.session_state.pop("scorecard_errors", None)


def score_interview() -> None:
    """A new conversation with the assessor, not the interviewer's (prompts/scorecard)."""
    canary, errors = canary_or_error()
    if canary is None:
        st.session_state["scorecard_errors"] = errors
        return
    messages = scorecard_messages(
        st.session_state["documents"], st.session_state["chat"], canary=canary
    )
    scorecard, errors = ask_structured(
        messages, Scorecard, "Writing your scorecard...", label="Scorecard"
    )
    if scorecard is not None:
        st.session_state["scorecard"] = check_scorecard(scorecard, canary=canary)
    st.session_state["scorecard_errors"] = errors


# streamlit run executes this file as __main__, so importing it does not draw the page.
if __name__ == "__main__":
    main()
