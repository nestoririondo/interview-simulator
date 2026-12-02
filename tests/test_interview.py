import pytest

from interview_sim.domain.interview import Difficulty, Persona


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
