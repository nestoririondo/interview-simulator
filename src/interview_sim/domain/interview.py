"""How the interviewer behaves. Each value is also a prompt file name in prompts/interview/."""

from enum import StrEnum


class Persona(StrEnum):
    FRIENDLY = "friendly"
    BLUNT = "blunt"
    UNHINGED = "unhinged"


class Difficulty(StrEnum):
    EASY = "easy"
    TOUGH = "tough"
    SADISTIC = "sadistic"
