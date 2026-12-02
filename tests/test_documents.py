import pytest

from interview_sim.domain.documents import MAX_CHARS, MIN_CHARS, Documents

VALID = "x" * MIN_CHARS


@pytest.mark.parametrize("length", [MIN_CHARS, MAX_CHARS])
def test_limits_are_inclusive(length: int) -> None:
    assert Documents.from_input("x" * length, "x" * length).errors() == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", "Please add your"),
        (" \n\t", "Please add your"),
        ("x" * (MIN_CHARS - 1), "too short: 99 of at least 100"),
        ("x" * (MAX_CHARS + 1), "too long: 15,001 of at most 15,000"),
    ],
)
def test_explains_the_problem(text: str, expected: str) -> None:
    [jd_error] = Documents.from_input(text, VALID).errors()
    [cv_error] = Documents.from_input(VALID, text).errors()
    assert expected in jd_error and "job description" in jd_error
    assert expected in cv_error and "CV" in cv_error


def test_reports_both_problems_at_once() -> None:
    assert len(Documents.from_input("", "").errors()) == 2


def test_strips_surrounding_whitespace() -> None:
    documents = Documents.from_input(f"\n {VALID} ", f" {VALID}\n")
    assert (documents.job_description, documents.cv) == (VALID, VALID)


def test_text_is_hidden_when_printed() -> None:
    assert VALID not in repr(Documents(VALID, VALID))
