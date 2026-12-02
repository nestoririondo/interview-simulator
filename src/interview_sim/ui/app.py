"""The Streamlit page. Run it with: uv run streamlit run src/interview_sim/ui/app.py"""

import logging

import streamlit as st
from openai import OpenAIError

from interview_sim.config import ConfigError, load_settings
from interview_sim.domain.documents import Documents
from interview_sim.domain.samples import Sample, load_sample
from interview_sim.llm.client import (
    VERBOSITIES,
    EmptyAnswerError,
    Reply,
    create_client,
    stream_messages,
)
from interview_sim.prompts.fit_analysis import build_messages

# The models the course allows. The first one is the default.
MODELS = ["openai/gpt-6-luna", "anthropic/claude-sonnet-5.5", "openai/gpt-6.1-sol"]
MAX_TOKENS = 4000
REASONING_EFFORTS = ["low", "medium", "high"]

SAMPLE_LABELS = {
    Sample.STRONG: "Strong match",
    Sample.PARTIAL: "Partial match",
    Sample.POOR: "Poor match (career change)",
}

logger = logging.getLogger(__name__)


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
    for key in ("documents", "analysis", "errors"):
        st.session_state.pop(key, None)


def submit(documents: Documents) -> None:
    errors = documents.errors()
    if not errors:
        st.session_state["documents"] = documents
        errors = analyse(documents)
    st.session_state["errors"] = errors


def analyse(documents: Documents) -> list[str]:
    """Call the model, show the answer as it arrives, and save it. Return any errors."""
    try:
        with st.spinner("Analysing your fit..."):
            stream = stream_messages(
                create_client(load_settings()),
                build_messages(documents),
                model=st.session_state["model"],
                max_tokens=st.session_state["max_tokens"],
                reasoning_effort=st.session_state["reasoning_effort"],
                verbosity=st.session_state["verbosity"],
            )
            st.write_stream(stream)
        st.session_state["analysis"] = stream.reply
    except ConfigError as error:
        return [str(error)]
    except EmptyAnswerError:
        return ["The model returned an empty answer. Please try again."]
    except OpenAIError as error:
        # Log only the type: the details could contain parts of the request.
        logger.error("Fit analysis failed: %s", type(error).__name__)
        return ["The model could not be reached or stopped early. Please try again."]
    return []


def show_result() -> None:
    for error in st.session_state.get("errors", []):
        st.error(error)

    reply: Reply | None = st.session_state.get("analysis")
    if reply is not None:
        st.markdown(reply.text)
        if reply.finish_reason != "stop":
            st.warning("This answer is incomplete, because the model stopped before the end.")


# streamlit run executes this file as __main__, so importing it does not draw the page.
if __name__ == "__main__":
    main()
