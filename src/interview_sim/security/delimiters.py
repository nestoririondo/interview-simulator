"""Wraps untrusted user text in XML tags and stops it from closing those tags early."""

import re
from collections.abc import Iterable


def escape_tag(tag: str, text: str) -> str:
    """Neutralise literal <tag> or </tag> markers inside untrusted text."""
    # Lookahead (?=...) matches only the '<' right before the tag name, keeping the rest intact.
    pattern = rf"<(?=\s*/?\s*{re.escape(tag)}\b)"
    return re.sub(pattern, "&lt;", text, flags=re.IGNORECASE)


def escape_tags(tags: Iterable[str], text: str) -> str:
    """Neutralise every listed <tag> or </tag> marker inside untrusted text."""
    for tag in tags:
        text = escape_tag(tag, text)
    return text


def wrap_untrusted(tag: str, text: str) -> str:
    """Place untrusted text inside <tag>...</tag> after neutralising tag breakout attempts."""
    safe = escape_tag(tag, text)
    return f"<{tag}>\n{safe}\n</{tag}>"
