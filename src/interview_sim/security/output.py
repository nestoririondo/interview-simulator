"""Output checks run before model text is shown or saved (ADR 0009)."""

import logging

from interview_sim.domain.scorecard import Scorecard

WITHHELD = "This reply was withheld."

logger = logging.getLogger(__name__)


def check_output(text: str, *, canary: str) -> str:
    """Withhold a reply that leaks the prompt canary (ADR 0009)."""
    if canary.lower() in text.lower():
        # Log only the event kind: never the canary itself or the reply, which may hold CV data.
        logger.warning("Output check withheld a reply: canary_leak")
        return WITHHELD
    return text


def check_scorecard(scorecard: Scorecard, *, canary: str) -> Scorecard:
    """Withhold the scorecard text fields if any of them leaks the prompt canary."""
    fields = (scorecard.verdict, *scorecard.strengths, *scorecard.improvements)
    needle = canary.lower()
    if any(needle in field.lower() for field in fields):
        logger.warning("Output check withheld a scorecard: canary_leak")
        return scorecard.model_copy(
            update={"verdict": WITHHELD, "strengths": [], "improvements": []}
        )
    return scorecard
