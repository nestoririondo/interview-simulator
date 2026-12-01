from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP_FILE = Path(__file__).resolve().parents[1] / "src/interview_sim/ui/app.py"


@pytest.fixture
def app() -> AppTest:
    return AppTest.from_file(str(APP_FILE)).run()


def shown_text(app: AppTest) -> list[str]:
    assert not app.exception
    return [element.value for element in app.markdown]


def test_first_run_shows_zero(app: AppTest) -> None:
    assert app.title[0].value == "Interview Simulator"
    assert shown_text(app) == ["Local variable: 0", "Session state: 0"]


def test_only_session_state_survives_reruns(app: AppTest) -> None:
    app.button[0].click().run()
    assert shown_text(app) == ["Local variable: 1", "Session state: 1"]

    app.button[0].click().run()
    assert shown_text(app) == ["Local variable: 1", "Session state: 2"]

    # A rerun without a click: st.button returns False again.
    app.run()
    assert shown_text(app) == ["Local variable: 0", "Session state: 2"]
