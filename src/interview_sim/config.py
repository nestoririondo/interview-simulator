"""Application settings, read from environment variables and the local .env file."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

API_KEY_VAR = "OPENROUTER_API_KEY"
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class ConfigError(Exception):
    """A required setting is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    # repr=False keeps the key out of print(settings), logs and tracebacks that show the object.
    openrouter_api_key: str = field(repr=False)


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build Settings from `env`, or from .env plus the process environment if omitted."""
    if env is None:
        load_dotenv(ENV_FILE)
        env = os.environ

    api_key = env.get(API_KEY_VAR, "").strip()
    if not api_key:
        raise ConfigError(
            f"{API_KEY_VAR} is not set. Copy .env.example to .env and add your OpenRouter key."
        )
    return Settings(openrouter_api_key=api_key)
