from pathlib import Path
from typing import cast

import pytest
from openai.types.chat import ChatCompletionMessageParam

from interview_sim.domain.documents import Documents
from interview_sim.domain.interview import MAX_QUESTIONS, Difficulty, Persona, TurnKind
from interview_sim.prompts import loader
from interview_sim.prompts.fit_analysis import FitAnalysisVariant, build_messages
from interview_sim.prompts.interview import closing_message, system_prompt
from interview_sim.prompts.loader import PROMPTS_DIR, PromptError, render_prompt
from interview_sim.prompts.scorecard import build_messages as scorecard_messages
from interview_sim.prompts.scorecard import transcript

VARIANTS = sorted(path.stem for path in (PROMPTS_DIR / "fit_analysis/system").glob("*.md"))
CANARY = "CANARY-fake-for-tests"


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


def test_fit_analysis_variants_match_prompt_files() -> None:
    assert set(VARIANTS) == set(FitAnalysisVariant)


@pytest.mark.parametrize("variant", FitAnalysisVariant)
def test_documents_go_only_in_the_user_message(variant: FitAnalysisVariant) -> None:
    jd, cv = "Pays $90k {remote}", "I know $job_description"
    system, user = build_messages(Documents(jd, cv), canary=CANARY, variant=variant)

    assert (system["role"], user["role"]) == ("system", "user")
    assert jd not in str(system) and cv not in str(system)
    assert user.get("content") == (
        f"<job_description>\n{jd}\n</job_description>\n\n<cv>\n{cv}\n</cv>"
    )


@pytest.mark.parametrize("variant", FitAnalysisVariant)
def test_every_fit_variant_inherits_shared_and_defensive_rules(variant: FitAnalysisVariant) -> None:
    system, _ = build_messages(Documents("JD", "CV"), canary=CANARY, variant=variant)
    content = str(system.get("content"))

    assert render_prompt(f"fit_analysis/system/{variant}") in content
    assert render_prompt("fit_analysis/rules") in content
    assert render_prompt("security/defensive_rules", canary=CANARY) in content


@pytest.mark.parametrize("bad_variant", ["unknown", "../user", ""])
def test_unknown_fit_variant_is_rejected(bad_variant: str) -> None:
    with pytest.raises(ValueError):
        build_messages(
            Documents("JD", "CV"), canary=CANARY, variant=cast(FitAnalysisVariant, bad_variant)
        )


@pytest.mark.parametrize("persona", Persona)
@pytest.mark.parametrize("difficulty", Difficulty)
def test_interviewer_gets_the_chosen_persona_and_difficulty(
    persona: Persona, difficulty: Difficulty
) -> None:
    prompt = system_prompt(persona, difficulty, canary=CANARY)

    assert render_prompt(f"interview/persona/{persona}") in prompt
    assert render_prompt(f"interview/difficulty/{difficulty}") in prompt
    for other in set(Persona) - {persona}:
        assert render_prompt(f"interview/persona/{other}") not in prompt
    for other in set(Difficulty) - {difficulty}:
        assert render_prompt(f"interview/difficulty/{other}") not in prompt


def test_interviewer_is_told_the_rules() -> None:
    prompt = system_prompt(Persona.FRIENDLY, Difficulty.EASY, canary=CANARY)
    assert f"You will ask {MAX_QUESTIONS} questions" in prompt
    assert "at most one follow-up" in prompt
    for kind in TurnKind:
        assert f"- {kind}:" in prompt


def test_closing_comes_from_the_app() -> None:
    message = closing_message()
    assert message["role"] == "system"
    assert "The interview is now over" in str(message.get("content"))


CHAT: list[ChatCompletionMessageParam] = [
    {"role": "assistant", "content": "Why React?"},
    {"role": "user", "content": "Hooks."},
    {"role": "assistant", "content": "Goodbye."},
]


def test_transcript_is_plain_text_in_one_user_message() -> None:
    documents = Documents(job_description="JD text", cv="CV text")
    system, user = scorecard_messages(documents, CHAT, canary=CANARY)
    content = str(user.get("content"))

    assert system["role"] == "system"
    assert "neutral interview assessor" in str(system.get("content"))
    assert "JD text" not in str(system.get("content"))
    assert user["role"] == "user"
    assert "<job_description>\nJD text\n</job_description>" in content
    assert "<cv>\nCV text\n</cv>" in content
    expected = "Interviewer: Why React?\n\nCandidate: Hooks.\n\nInterviewer: Goodbye."
    assert f"<transcript>\n{expected}\n</transcript>" in content


def test_transcript_leaves_out_system_messages() -> None:
    chat: list[ChatCompletionMessageParam] = [{"role": "system", "content": "Be nice."}, *CHAT]
    assert "Be nice." not in transcript(chat)
