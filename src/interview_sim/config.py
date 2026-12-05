"""Application settings, read from environment variables and the local .env file."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

API_KEY_VAR = "OPENROUTER_API_KEY"
CANARY_VAR = "PROMPT_CANARY"
# A short canary could appear in an ordinary answer by chance and withhold a good reply.
MIN_CANARY_CHARS = 12
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class ConfigError(Exception):
    """A required setting is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    # repr=False keeps the key out of print(settings), logs and tracebacks that show the object.
    openrouter_api_key: str = field(repr=False)


def _environment(env: Mapping[str, str] | None) -> Mapping[str, str]:
    """Return `env`, or the process environment after loading .env if it is omitted."""
    if env is not None:
        return env
    load_dotenv(ENV_FILE)
    return os.environ


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build Settings from `env`, or from .env plus the process environment if omitted."""
    api_key = _environment(env).get(API_KEY_VAR, "").strip()
    if not api_key:
        raise ConfigError(
            f"{API_KEY_VAR} is not set. Copy .env.example to .env and add your OpenRouter key."
        )
    return Settings(openrouter_api_key=api_key)


def load_canary(env: Mapping[str, str] | None = None) -> str:
    """Return the secret marker hidden in the system prompt (ADR 0009).

    Kept apart from Settings: only the prompt builders and the output check need it, so scripts
    that just call the API do not have to set it. A missing value is an error, not a default,
    because a silent fallback would switch the check off without anyone noticing.
    """
    canary = _environment(env).get(CANARY_VAR, "").strip()
    if not canary:
        raise ConfigError(f"{CANARY_VAR} is not set. Add it to .env (see .env.example).")
    if len(canary) < MIN_CANARY_CHARS:
        raise ConfigError(f"{CANARY_VAR} is too short: use at least {MIN_CANARY_CHARS} characters.")
    return canary
