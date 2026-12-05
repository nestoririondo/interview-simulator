"""Builds the interviewer's prompts and messages."""

from collections.abc import Sequence

from openai.types.chat import ChatCompletionMessageParam

from interview_sim.domain.documents import Documents
from interview_sim.domain.interview import MAX_QUESTIONS, Difficulty, Persona
from interview_sim.prompts.fit_analysis import DOCUMENT_TAGS
from interview_sim.prompts.loader import render_prompt
from interview_sim.security.delimiters import escape_tags, wrap_untrusted


def system_prompt(persona: Persona, difficulty: Difficulty, *, canary: str) -> str:
    prompt = render_prompt(
        "interview/system",
        # From the domain constant, so the prompt and the code that counts can't disagree.
        max_questions=str(MAX_QUESTIONS),
        persona=render_prompt(f"interview/persona/{persona}"),
        difficulty=render_prompt(f"interview/difficulty/{difficulty}"),
    )
    return f"{prompt}\n\n{render_prompt('security/defensive_rules', canary=canary)}"


def closing_message() -> ChatCompletionMessageParam:
    """Added after the whole chat when the code decides the interview is over (ADR 0007)."""
    # A system message, because the instruction comes from the app, not from the candidate.
    # A user message would look as if the candidate had said it.
    return {"role": "system", "content": render_prompt("interview/closing")}


def build_messages(
    documents: Documents,
    chat: Sequence[ChatCompletionMessageParam],
    persona: Persona,
    difficulty: Difficulty,
    *,
    canary: str,
    closing: bool = False,
) -> list[ChatCompletionMessageParam]:
    """Assemble the interviewer call with escaped documents and wrapped candidate replies."""
    # The documents are untrusted, so they go in a user message and never in the system one.
    docs_message: ChatCompletionMessageParam = {
        "role": "user",
        "content": render_prompt(
            "fit_analysis/user",
            job_description=escape_tags(DOCUMENT_TAGS, documents.job_description),
            cv=escape_tags(DOCUMENT_TAGS, documents.cv),
        ),
    }
    return [
        {"role": "system", "content": system_prompt(persona, difficulty, canary=canary)},
        docs_message,
        *(wrap_turn(message) for message in chat),
        # After the whole chat, so it is the last thing the model reads.
        *([closing_message()] if closing else []),
    ]


def wrap_turn(message: ChatCompletionMessageParam) -> ChatCompletionMessageParam:
    """Wrap candidate replies in <candidate_answer> tags without mutating chat history."""
    if message["role"] == "user":
        return {
            "role": "user",
            "content": wrap_untrusted("candidate_answer", str(message["content"])),
        }
    return message
