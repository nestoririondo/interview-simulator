from dataclasses import FrozenInstanceError

import pytest

from interview_sim.config import (
    API_KEY_VAR,
    CANARY_VAR,
    MIN_CANARY_CHARS,
    ConfigError,
    Settings,
    load_canary,
    load_settings,
)

FAKE_KEY = "fake-key-for-tests"
FAKE_CANARY = "CANARY-fake-for-tests"


@pytest.fixture
def settings() -> Settings:
    return load_settings({API_KEY_VAR: FAKE_KEY})


def test_loads_key(settings: Settings) -> None:
    assert settings.openrouter_api_key == FAKE_KEY


def test_strips_whitespace_around_key() -> None:
    assert load_settings({API_KEY_VAR: f"  {FAKE_KEY}\n"}).openrouter_api_key == FAKE_KEY


@pytest.mark.parametrize("env", [{}, {API_KEY_VAR: ""}, {API_KEY_VAR: "   "}])
def test_missing_or_blank_key_explains_the_fix(env: dict[str, str]) -> None:
    with pytest.raises(ConfigError, match=r"Copy \.env\.example to \.env"):
        load_settings(env)


def test_key_is_hidden_when_printed(settings: Settings) -> None:
    assert FAKE_KEY not in str(settings)
    assert FAKE_KEY not in repr(settings)


def test_settings_cannot_be_changed(settings: Settings) -> None:
    with pytest.raises(FrozenInstanceError):
        settings.openrouter_api_key = "other"  # pyright: ignore[reportAttributeAccessIssue]


def test_loads_canary() -> None:
    assert load_canary({CANARY_VAR: FAKE_CANARY}) == FAKE_CANARY


def test_strips_whitespace_around_canary() -> None:
    assert load_canary({CANARY_VAR: f"  {FAKE_CANARY}\n"}) == FAKE_CANARY


@pytest.mark.parametrize("env", [{}, {CANARY_VAR: ""}, {CANARY_VAR: "   "}])
def test_missing_or_blank_canary_explains_the_fix(env: dict[str, str]) -> None:
    with pytest.raises(ConfigError, match=r"PROMPT_CANARY is not set.*\.env\.example"):
        load_canary(env)


def test_too_short_canary_is_refused() -> None:
    with pytest.raises(ConfigError, match=f"at least {MIN_CANARY_CHARS} characters"):
        load_canary({CANARY_VAR: "x" * (MIN_CANARY_CHARS - 1)})


def test_canary_is_read_from_the_process_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(CANARY_VAR, FAKE_CANARY)
    assert load_canary() == FAKE_CANARY
