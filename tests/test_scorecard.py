import pytest
from pydantic import ValidationError

from interview_sim.domain.scorecard import Scorecard

VALID = {
    "score": 7,
    "verdict": "Hire, because the testing work is strong.",
    "strengths": ["Clear Playwright example"],
    "improvements": ["Give numbers for the leadership period"],
}


def test_scorecard_is_read_from_json() -> None:
    scorecard = Scorecard.model_validate(VALID)
    assert scorecard.score == 7
    assert scorecard.strengths == ["Clear Playwright example"]


@pytest.mark.parametrize("score", [0, 11, -3])
def test_score_must_be_between_1_and_10(score: int) -> None:
    with pytest.raises(ValidationError):
        Scorecard.model_validate({**VALID, "score": score})


@pytest.mark.parametrize(
    "broken",
    [
        {k: v for k, v in VALID.items() if k != "verdict"},  # missing field
        {**VALID, "hire": True},  # extra field
        {**VALID, "strengths": "Clear Playwright example"},  # text instead of a list
    ],
)
def test_invalid_scorecard_is_refused(broken: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Scorecard.model_validate(broken)


def test_schema_is_strict_and_shows_the_range() -> None:
    schema = Scorecard.model_json_schema()
    assert schema["additionalProperties"] is False
    assert schema["required"] == ["score", "verdict", "strengths", "improvements"]
    score = schema["properties"]["score"]
    assert (score["minimum"], score["maximum"]) == (1, 10)
    # No "$ref" anywhere, so no strict-mode trouble with keys next to one.
    assert "$defs" not in schema
