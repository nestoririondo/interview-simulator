"""Builds the interviewer's prompts."""

from openai.types.chat import ChatCompletionMessageParam

from interview_sim.domain.interview import MAX_QUESTIONS, Difficulty, Persona
from interview_sim.prompts.loader import render_prompt


def system_prompt(persona: Persona, difficulty: Difficulty) -> str:
    return render_prompt(
        "interview/system",
        # From the domain constant, so the prompt and the code that counts can't disagree.
        max_questions=str(MAX_QUESTIONS),
        persona=render_prompt(f"interview/persona/{persona}"),
        difficulty=render_prompt(f"interview/difficulty/{difficulty}"),
    )


def closing_message() -> ChatCompletionMessageParam:
    """Added after the whole chat when the code decides the interview is over (ADR 0007)."""
    # A system message, because the instruction comes from the app, not from the candidate.
    # A user message would look as if the candidate had said it.
    return {"role": "system", "content": render_prompt("interview/closing")}
