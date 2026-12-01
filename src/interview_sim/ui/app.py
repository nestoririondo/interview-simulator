"""The Streamlit page. Run it with: uv run streamlit run src/interview_sim/ui/app.py"""

import streamlit as st

from interview_sim.domain.documents import Documents


def main() -> None:
    st.set_page_config(page_title="Interview Simulator")
    st.title("Interview Simulator")

    # Inside a form, editing a field does not rerun the script. Only submitting does.
    with st.form("setup"):
        job_description = st.text_area("Job description", key="job_description", height=200)
        cv = st.text_area("CV", key="cv", height=200)
        submitted = st.form_submit_button("Continue", key="submit", type="primary")

    if submitted:
        save_documents(Documents.from_input(job_description, cv))

    if "documents" in st.session_state:
        st.success("Your job description and CV are ready.")


def save_documents(documents: Documents) -> None:
    errors = documents.errors()
    for error in errors:
        st.error(error)

    if errors:
        # Forget an earlier valid submission, so the page never mixes old and new input.
        st.session_state.pop("documents", None)
    else:
        st.session_state["documents"] = documents


# streamlit run executes this file as __main__, so importing it does not draw the page.
if __name__ == "__main__":
    main()
