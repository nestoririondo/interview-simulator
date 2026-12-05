import socket
from pathlib import Path
from typing import NoReturn

import pytest

from interview_sim import config


@pytest.fixture(autouse=True)
def no_real_calls(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Every test runs without the real API key and without a network."""

    def blocked(*args: object, **kwargs: object) -> NoReturn:
        raise OSError("Tests must not use the network.")

    monkeypatch.setattr(config, "ENV_FILE", tmp_path / "no.env")
    monkeypatch.delenv(config.API_KEY_VAR, raising=False)
    monkeypatch.delenv(config.CANARY_VAR, raising=False)
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
