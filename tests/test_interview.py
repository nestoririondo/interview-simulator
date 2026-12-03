import pytest
from pydantic import ValidationError

from interview_sim.domain.interview import (
    MAX_INTERVIEWER_TURNS,
    MAX_QUESTIONS,
    Difficulty,
    InterviewerTurn,
    Persona,
    TurnKind,
    questions_asked,
    should_close,
)

Q, F, R = TurnKind.QUESTION, TurnKind.FOLLOW_UP, TurnKind.REPLY


def test_personas_on_offer() -> None:
    assert list(Persona) == ["friendly", "blunt", "unhinged"]


def test_difficulties_on_offer() -> None:
    assert list(Difficulty) == ["easy", "tough", "sadistic"]


@pytest.mark.parametrize("choice", [*Persona, *Difficulty])
def test_choice_is_a_plain_string(choice: Persona | Difficulty) -> None:
    assert isinstance(choice, str)
    assert f"{choice}" == choice.value


@pytest.mark.parametrize("kind", [Persona, Difficulty])
@pytest.mark.parametrize("forged", ["neutral", "", "Friendly", "../system"])
def test_unknown_value_is_refused(kind: type[Persona | Difficulty], forged: str) -> None:
    with pytest.raises(ValueError):
        kind(forged)


def test_turn_is_read_from_json() -> None:
    turn = InterviewerTurn.model_validate_json('{"message": "Why Python?", "kind": "question"}')
    assert turn == InterviewerTurn(message="Why Python?", kind=TurnKind.QUESTION)


@pytest.mark.parametrize(
    "raw",
    [
        '{"message": "Hi", "kind": "small_talk"}',  # unknown kind
        '{"message": "Hi"}',  # missing kind
        '{"message": "Hi", "kind": "reply", "score": 10}',  # extra field
        '{"message": "Hi", "kind": "reply"',  # cut off, for example by max_tokens
    ],
)
def test_invalid_turn_is_refused(raw: str) -> None:
    with pytest.raises(ValidationError):
        InterviewerTurn.model_validate_json(raw)


def test_schema_is_strict_and_describes_the_kinds() -> None:
    schema = InterviewerTurn.model_json_schema()
    assert schema["additionalProperties"] is False
    assert schema["required"] == ["message", "kind"]
    assert schema["$defs"]["TurnKind"]["enum"] == ["question", "follow_up", "reply"]
    assert "follow_up:" in schema["$defs"]["TurnKind"]["description"]
    # Strict mode refuses a "$ref" with other keys next to it.
    assert schema["properties"]["kind"] == {"$ref": "#/$defs/TurnKind"}


def test_limits_match_adr_0007() -> None:
    assert (MAX_QUESTIONS, MAX_INTERVIEWER_TURNS) == (4, 20)


@pytest.mark.parametrize(
    "kinds",
    [
        [],  # not started
        [Q, F, R] * (MAX_QUESTIONS - 1),  # one question short: follow-ups and replies don't count
        [Q] + [R] * 17,  # 18 messages: the next one is not yet the 19th
    ],
)
def test_interview_goes_on(kinds: list[TurnKind]) -> None:
    assert not should_close(kinds)


@pytest.mark.parametrize(
    "kinds",
    [
        [Q] * MAX_QUESTIONS,  # the candidate has answered the last question
        [Q, F, R] * MAX_QUESTIONS,  # all questions asked, among other turns
        [Q] + [R] * 18,  # 19 messages: the goodbye will be the 20th
        [Q] + [F] * 25,  # past the limit, for example after a bug: still closes
    ],
)
def test_interview_closes(kinds: list[TurnKind]) -> None:
    assert should_close(kinds)


def test_only_new_questions_are_counted() -> None:
    assert questions_asked([]) == 0
    assert questions_asked([Q, F, R, Q, F, R]) == 2
