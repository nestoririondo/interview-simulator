"""Reads prompt templates from prompts/*.md and fills in their placeholders."""

from pathlib import Path
from string import Template

PROMPTS_DIR = Path(__file__).resolve().parents[3] / "prompts"


class PromptError(Exception):
    """A prompt file is missing, or its placeholders do not match the given values."""


def render_prompt(name: str, /, **values: str) -> str:
    """Fill in a prompt file. `name` is its path inside prompts/, without the .md ending."""
    path = PROMPTS_DIR / f"{name}.md"
    try:
        template = Template(path.read_text(encoding="utf-8").strip())
    except FileNotFoundError as error:
        raise PromptError(f"Prompt file not found: {path}") from error

    if not template.is_valid():
        raise PromptError(f"Prompt '{name}' has a stray $. Write $$ for a literal dollar sign.")

    # substitute() ignores unused values, so a template without $cv would silently drop the CV.
    expected = sorted(template.get_identifiers())
    given = sorted(values)
    if expected != given:
        raise PromptError(f"Prompt '{name}' needs the values {expected}, but got {given}.")

    return template.substitute(values)
