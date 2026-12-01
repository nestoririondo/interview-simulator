"""The Streamlit page. Run it with: uv run streamlit run src/interview_sim/ui/app.py"""

import streamlit as st


def main() -> None:
    st.set_page_config(page_title="Interview Simulator")
    st.title("Interview Simulator")

    # Streamlit runs this whole script again on every interaction, so this resets to 0 each time.
    local_clicks = 0
    # session_state survives reruns. Set the default only on the first run.
    if "clicks" not in st.session_state:
        st.session_state["clicks"] = 0

    if st.button("Click me"):
        local_clicks += 1
        st.session_state["clicks"] += 1

    st.write(f"Local variable: {local_clicks}")
    st.write(f"Session state: {st.session_state['clicks']}")


# streamlit run executes this file as __main__, so importing it does not draw the page.
if __name__ == "__main__":
    main()
