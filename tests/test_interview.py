import pytest
from pydantic import ValidationError

from interview_sim.domain.interview import Difficulty, InterviewerTurn, Persona, TurnKind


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
