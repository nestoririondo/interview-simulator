from dataclasses import FrozenInstanceError

import pytest

from interview_sim.config import API_KEY_VAR, ConfigError, Settings, load_settings

FAKE_KEY = "fake-key-for-tests"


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
