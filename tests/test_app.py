from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from interview_sim.domain.documents import MIN_CHARS, Documents

APP_FILE = Path(__file__).resolve().parents[1] / "src/interview_sim/ui/app.py"
VALID = "x" * MIN_CHARS


@pytest.fixture
def app() -> AppTest:
    return AppTest.from_file(str(APP_FILE)).run()


def submit(app: AppTest, job_description: str, cv: str) -> None:
    app.text_area(key="job_description").set_value(job_description)
    app.text_area(key="cv").set_value(cv)
    app.button(key="submit").click().run()
    assert not app.exception


def test_first_run_shows_no_messages(app: AppTest) -> None:
    assert not app.exception
    assert not app.error and not app.success


def test_valid_documents_are_saved(app: AppTest) -> None:
    submit(app, VALID, f" {VALID} ")
    assert app.session_state["documents"] == Documents(VALID, VALID)
    assert len(app.success) == 1

    # The confirmation survives a rerun in which nothing was submitted.
    app.run()
    assert len(app.success) == 1


def test_shows_every_error(app: AppTest) -> None:
    submit(app, "", "too short")
    assert len(app.error) == 2
    assert "documents" not in app.session_state


def test_invalid_resubmit_forgets_the_old_documents(app: AppTest) -> None:
    submit(app, VALID, VALID)
    submit(app, VALID, "")
    assert "documents" not in app.session_state
    assert not app.success
