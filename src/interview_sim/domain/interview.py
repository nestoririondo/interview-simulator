"""How the interviewer behaves, and the shape of each interviewer reply.

Persona and Difficulty values are also prompt file names in prompts/interview/.
"""

from collections.abc import Sequence
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Persona(StrEnum):
    FRIENDLY = "friendly"
    BLUNT = "blunt"
    UNHINGED = "unhinged"


class Difficulty(StrEnum):
    EASY = "easy"
    TOUGH = "tough"
    SADISTIC = "sadistic"


MAX_QUESTIONS = 4  # ADR 0007, lowered from 6 after the first real run
# Safety limit on all interviewer messages, the goodbye included, because follow-ups and replies
# don't count as questions and could otherwise go on for ever (ADR 0007).
MAX_INTERVIEWER_TURNS = 20


# The model reads the JSON schema of InterviewerTurn. Pydantic copies class docstrings and field
# descriptions into it, so those are written for the model. Notes for developers go in comments.


# Only QUESTION counts towards MAX_QUESTIONS (ADR 0007).
class TurnKind(StrEnum):
    """question: a new interview question on a new topic.
    follow_up: a question about the candidate's last answer.
    reply: an answer to something the candidate asked or said, with no new question."""

    QUESTION = "question"
    FOLLOW_UP = "follow_up"
    REPLY = "reply"


class InterviewerTurn(BaseModel):
    """Your next message in the interview."""

    # Unknown fields are refused. The schema then says "additionalProperties": false, which the
    # strict JSON schema mode of the API requires.
    model_config = ConfigDict(extra="forbid")

    message: str = Field(description="What you say to the candidate.")
    # No description here: strict mode refuses a "$ref" with other keys next to it.
    # The meaning of each kind is in the TurnKind docstring instead.
    kind: TurnKind


def should_close(kinds: Sequence[TurnKind]) -> bool:
    """Whether the interviewer's next message must be the goodbye.

    `kinds` has one entry per interviewer message so far, oldest first.
    """
    # The code counts, not the model, so the end doesn't depend on the model obeying the prompt.
    # The goodbye itself is a turn, so it has to fit within the safety limit.
    return questions_asked(kinds) >= MAX_QUESTIONS or len(kinds) >= MAX_INTERVIEWER_TURNS - 1


def questions_asked(kinds: Sequence[TurnKind]) -> int:
    """How many of the interviewer's messages were new questions. Follow-ups and replies aren't."""
    return kinds.count(TurnKind.QUESTION)
