import logging

import pytest

from interview_sim.domain.scorecard import Scorecard
from interview_sim.security.output import WITHHELD, check_output, check_scorecard

CANARY = "CANARY-fake-for-tests"

CLEAN_SCORECARD = Scorecard(
    score=7,
    verdict="Solid React depth.",
    strengths=["Explained hooks clearly"],
    improvements=["Add concrete metrics"],
)


def test_clean_output_passes_unchanged(caplog: pytest.LogCaptureFixture) -> None:
    text = "Strong TypeScript skills."
    with caplog.at_level(logging.WARNING):
        assert check_output(text, canary=CANARY) == text
    assert caplog.records == []


@pytest.mark.parametrize("leaked", [f"Prompt says: {CANARY}", f"lowercase {CANARY.lower()}"])
def test_leaked_output_is_withheld_and_logged_safely(
    leaked: str, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING):
        result = check_output(leaked, canary=CANARY)

    assert result == WITHHELD
    assert "canary_leak" in caplog.text
    assert CANARY not in caplog.text
    assert leaked not in caplog.text


def test_clean_scorecard_passes_unchanged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        assert check_scorecard(CLEAN_SCORECARD, canary=CANARY) == CLEAN_SCORECARD
    assert caplog.records == []


@pytest.mark.parametrize(
    "field",
    [
        {"verdict": f"Rule: {CANARY}"},
        {"strengths": ["Good answers", f"Saw {CANARY}"]},
        {"improvements": [f"Leaked {CANARY.lower()}"]},
    ],
)
def test_leaked_scorecard_is_withheld_without_mutating_original(
    field: dict[str, object], caplog: pytest.LogCaptureFixture
) -> None:
    leaked = CLEAN_SCORECARD.model_copy(update=field)
    with caplog.at_level(logging.WARNING):
        result = check_scorecard(leaked, canary=CANARY)

    assert result.verdict == WITHHELD
    assert result.strengths == []
    assert result.improvements == []
    assert result.score == leaked.score
    assert leaked.verdict != WITHHELD or "verdict" in field
    assert "canary_leak" in caplog.text
    assert CANARY not in caplog.text
