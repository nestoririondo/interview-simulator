from unittest.mock import MagicMock

import pytest
from openai.types.chat import ChatCompletion, ChatCompletionMessageParam

from interview_sim.config import Settings
from interview_sim.llm.client import (
    BASE_URL,
    EmptyAnswerError,
    Reply,
    create_client,
    send_messages,
)

MESSAGES: list[ChatCompletionMessageParam] = [{"role": "user", "content": "hi"}]


def fake_client(content: str | None, finish_reason: str) -> MagicMock:
    """Stands in for the OpenAI client and always returns the same response."""
    message = {"role": "assistant", "content": content}
    client = MagicMock()
    client.chat.completions.create.return_value = ChatCompletion.model_validate(
        {
            "id": "gen-1",
            "object": "chat.completion",
            "created": 1,
            "model": "m",
            "choices": [{"index": 0, "finish_reason": finish_reason, "message": message}],
            "usage": {
                "prompt_tokens": 31,
                "completion_tokens": 30,
                "total_tokens": 61,
                "cost": 1.81e-05,
            },
        }
    )
    return client


def send(client: MagicMock) -> Reply:
    return send_messages(client, MESSAGES, model="m", max_tokens=50, reasoning_effort="low")


def test_returns_text_usage_and_cost() -> None:
    assert send(fake_client("Hello", "stop")) == Reply("Hello", "stop", 31, 30, 1.81e-05)


def test_sends_our_settings() -> None:
    client = fake_client("Hello", "stop")
    send(client)
    client.chat.completions.create.assert_called_once_with(
        model="m",
        messages=MESSAGES,
        max_tokens=50,
        extra_body={"reasoning": {"effort": "low"}},
    )


@pytest.mark.parametrize("content", [None, ""])
def test_empty_answer_raises(content: str | None) -> None:
    with pytest.raises(EmptyAnswerError, match="length"):
        send(fake_client(content, "length"))


def test_create_client_points_at_openrouter() -> None:
    client = create_client(Settings(openrouter_api_key="fake"))
    assert str(client.base_url).rstrip("/") == BASE_URL
