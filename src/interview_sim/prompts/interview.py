"""Builds the interviewer's system prompt."""

from interview_sim.domain.interview import Difficulty, Persona
from interview_sim.prompts.loader import render_prompt


def system_prompt(persona: Persona, difficulty: Difficulty) -> str:
    return render_prompt(
        "interview/system",
        persona=render_prompt(f"interview/persona/{persona}"),
        difficulty=render_prompt(f"interview/difficulty/{difficulty}"),
    )
