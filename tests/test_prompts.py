from pathlib import Path

import pytest

from interview_sim.domain.documents import Documents
from interview_sim.domain.interview import MAX_QUESTIONS, Difficulty, Persona, TurnKind
from interview_sim.prompts import loader
from interview_sim.prompts.fit_analysis import build_messages
from interview_sim.prompts.interview import closing_message, system_prompt
from interview_sim.prompts.loader import PROMPTS_DIR, PromptError, render_prompt

VARIANTS = sorted(path.stem for path in (PROMPTS_DIR / "fit_analysis/system").glob("*.md"))


@pytest.fixture
def prompts_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Points the loader at an empty temporary folder."""
    monkeypatch.setattr(loader, "PROMPTS_DIR", tmp_path)
    return tmp_path


def test_fills_in_the_blanks(prompts_dir: Path) -> None:
    (prompts_dir / "hello.md").write_text("Hi $name, that is $$5.\n", encoding="utf-8")
    assert render_prompt("hello", name="Ada") == "Hi Ada, that is $5."


def test_missing_file(prompts_dir: Path) -> None:
    with pytest.raises(PromptError, match="not found"):
        render_prompt("nope")


def test_stray_dollar(prompts_dir: Path) -> None:
    (prompts_dir / "bad.md").write_text("Earns $ 90k", encoding="utf-8")
    with pytest.raises(PromptError, match="stray"):
        render_prompt("bad")


@pytest.mark.parametrize("values", [{}, {"cv": "x", "extra": "y"}, {"cvv": "x"}])
def test_values_must_match_the_blanks(prompts_dir: Path, values: dict[str, str]) -> None:
    (prompts_dir / "cv.md").write_text("$cv", encoding="utf-8")
    with pytest.raises(PromptError, match="needs the values"):
        render_prompt("cv", **values)


def test_zero_shot_exists() -> None:
    assert "zero_shot" in VARIANTS


@pytest.mark.parametrize("variant", VARIANTS)
def test_documents_go_only_in_the_user_message(variant: str) -> None:
    jd, cv = "Pays $90k {remote}", "I know $job_description"
    system, user = build_messages(Documents(jd, cv), variant=variant)

    assert (system["role"], user["role"]) == ("system", "user")
    assert jd not in str(system) and cv not in str(system)
    assert user.get("content") == (
        f"<job_description>\n{jd}\n</job_description>\n\n<cv>\n{cv}\n</cv>"
    )


@pytest.mark.parametrize("persona", Persona)
@pytest.mark.parametrize("difficulty", Difficulty)
def test_interviewer_gets_the_chosen_persona_and_difficulty(
    persona: Persona, difficulty: Difficulty
) -> None:
    prompt = system_prompt(persona, difficulty)

    assert render_prompt(f"interview/persona/{persona}") in prompt
    assert render_prompt(f"interview/difficulty/{difficulty}") in prompt
    for other in set(Persona) - {persona}:
        assert render_prompt(f"interview/persona/{other}") not in prompt
    for other in set(Difficulty) - {difficulty}:
        assert render_prompt(f"interview/difficulty/{other}") not in prompt


def test_interviewer_is_told_the_rules() -> None:
    prompt = system_prompt(Persona.FRIENDLY, Difficulty.EASY)
    assert f"You will ask {MAX_QUESTIONS} questions" in prompt
    assert "at most one follow-up" in prompt
    for kind in TurnKind:
        assert f"- {kind}:" in prompt


def test_closing_comes_from_the_app() -> None:
    message = closing_message()
    assert message["role"] == "system"
    assert "The interview is now over" in str(message.get("content"))
