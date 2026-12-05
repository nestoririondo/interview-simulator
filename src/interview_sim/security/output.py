"""Output checks run before model text is shown or saved (ADR 0009)."""

import logging
import re
from collections.abc import Iterable, Iterator
from urllib.parse import urlsplit

from interview_sim.domain.scorecard import Scorecard

WITHHELD = "This reply was withheld."
IMAGE_REMOVED = "(image removed)"

# Inline markdown image syntax: ![alt](url) or ![alt](url "optional title").
_IMAGE_PATTERN = re.compile(r"!\[[^\]]*\]\((?P<target>[^)]*)\)")
# Trailing fragment that could still become ![alt](url) once more chunks arrive:
# mid-URL, right after "]", inside alt text, or a lone trailing "!".
_INCOMPLETE_IMAGE = re.compile(r"(?:!\[[^\]]*\]\([^)]*|!\[[^\]]*\]|!\[[^\]]*|!)$")

logger = logging.getLogger(__name__)


def _extract_host(target: str) -> str:
    """Return only the host of a markdown image target, never its path or query string."""
    stripped = target.strip()
    if not stripped:
        return "unknown"
    raw_url = stripped.split(maxsplit=1)[0].strip("<>")
    return urlsplit(raw_url).hostname or "unknown"


def _replace_image(match: re.Match[str]) -> str:
    host = _extract_host(match.group("target"))
    # Log only the event kind and host: the path or query string may carry exfiltrated CV data.
    logger.warning("Output check removed an image: markdown_image host=%s", host)
    return IMAGE_REMOVED


def neutralise_images(text: str) -> str:
    """Rewrite markdown images to plain text so the browser never fetches their URLs (ADR 0009)."""
    return _IMAGE_PATTERN.sub(_replace_image, text)


def neutralise_stream(chunks: Iterable[str]) -> Iterator[str]:
    """Yield stream chunks with markdown images neutralised, even across chunk boundaries."""
    pending = ""
    for chunk in chunks:
        buffer = neutralise_images(pending + chunk)
        tail = _INCOMPLETE_IMAGE.search(buffer)
        if tail is None:
            safe, pending = buffer, ""
        else:
            safe, pending = buffer[: tail.start()], buffer[tail.start() :]
        if safe:
            yield safe
    if pending:
        yield pending


def check_output(text: str, *, canary: str) -> str:
    """Withhold a canary leak and neutralise markdown images in a reply (ADR 0009)."""
    if canary.lower() in text.lower():
        # Log only the event kind: never the canary itself or the reply, which may hold CV data.
        logger.warning("Output check withheld a reply: canary_leak")
        return WITHHELD
    return neutralise_images(text)


def check_scorecard(scorecard: Scorecard, *, canary: str) -> Scorecard:
    """Withhold canary leaks and neutralise markdown images across scorecard text fields."""
    fields = (scorecard.verdict, *scorecard.strengths, *scorecard.improvements)
    needle = canary.lower()
    if any(needle in field.lower() for field in fields):
        logger.warning("Output check withheld a scorecard: canary_leak")
        return scorecard.model_copy(
            update={"verdict": WITHHELD, "strengths": [], "improvements": []}
        )
    return scorecard.model_copy(
        update={
            "verdict": neutralise_images(scorecard.verdict),
            "strengths": [neutralise_images(item) for item in scorecard.strengths],
            "improvements": [neutralise_images(item) for item in scorecard.improvements],
        }
    )
