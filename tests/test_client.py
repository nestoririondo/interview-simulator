from typing import Any
from unittest.mock import MagicMock

import pytest
from openai.types.chat import ChatCompletion, ChatCompletionChunk, ChatCompletionMessageParam

from interview_sim.config import Settings
from interview_sim.domain.interview import InterviewerTurn, TurnKind
from interview_sim.llm.client import (
    BASE_URL,
    TIMEOUT_SECONDS,
    EmptyAnswerError,
    InvalidAnswerError,
    Reply,
    ReplyStream,
    StructuredReply,
    create_client,
    send_messages,
    send_structured,
    send_structured_reply,
    stream_messages,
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
    assert client.max_retries == 0
    assert client.timeout == TIMEOUT_SECONDS


def send_turn(client: MagicMock) -> InterviewerTurn:
    return send_structured(
        client,
        MESSAGES,
        InterviewerTurn,
        model="m",
        max_tokens=50,
        reasoning_effort="low",
        verbosity="low",
    )


def test_structured_answer_is_checked_and_returned() -> None:
    client = fake_client('{"message": "Why Python?", "kind": "question"}', "stop")
    assert send_turn(client) == InterviewerTurn(message="Why Python?", kind=TurnKind.QUESTION)


def test_structured_reply_returns_value_with_usage_and_cost() -> None:
    raw = '{"message": "Why Python?", "kind": "question"}'
    client = fake_client(raw, "stop")
    result = send_structured_reply(
        client,
        MESSAGES,
        InterviewerTurn,
        model="m",
        max_tokens=50,
        reasoning_effort="low",
        verbosity="low",
    )
    assert result == StructuredReply(
        value=InterviewerTurn(message="Why Python?", kind=TurnKind.QUESTION),
        reply=Reply(raw, "stop", 31, 30, 1.81e-05),
    )


def test_structured_call_sends_the_strict_schema() -> None:
    client = fake_client('{"message": "Hi", "kind": "reply"}', "stop")
    send_turn(client)
    client.chat.completions.create.assert_called_once_with(
        model="m",
        messages=MESSAGES,
        max_tokens=50,
        verbosity="low",
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "InterviewerTurn",
                "strict": True,
                "schema": InterviewerTurn.model_json_schema(),
            },
        },
        extra_body={"reasoning": {"effort": "low"}},
    )


@pytest.mark.parametrize(
    ("content", "finish_reason"),
    [
        ('{"message": "Why Py', "length"),  # cut off by max_tokens
        ('{"message": "Hi", "kind": "chitchat"}', "stop"),  # schema ignored
        ("Sure! Here is my question.", "stop"),  # not JSON at all
    ],
)
def test_structured_answer_that_breaks_the_schema_raises(content: str, finish_reason: str) -> None:
    with pytest.raises(InvalidAnswerError, match=f"InterviewerTurn.*{finish_reason}"):
        send_turn(fake_client(content, finish_reason))


def test_empty_structured_answer_raises() -> None:
    with pytest.raises(EmptyAnswerError):
        send_turn(fake_client(None, "length"))


def chunk(choices: list[dict[str, Any]], usage: dict[str, Any] | None) -> ChatCompletionChunk:
    return ChatCompletionChunk.model_validate(
        {
            "id": "gen-1",
            "object": "chat.completion.chunk",
            "created": 1,
            "model": "m",
            "choices": choices,
            "usage": usage,
        }
    )


def text_chunk(text: str | None, finish_reason: str | None = None) -> ChatCompletionChunk:
    choice = {"index": 0, "delta": {"content": text}, "finish_reason": finish_reason}
    return chunk([choice], None)


# The last piece has the usage and no choices.
USAGE_CHUNK = chunk(
    [], {"prompt_tokens": 31, "completion_tokens": 30, "total_tokens": 61, "cost": 1.81e-05}
)


def streaming_client(*chunks: ChatCompletionChunk) -> MagicMock:
    client = MagicMock()
    sdk_stream = client.chat.completions.create.return_value
    sdk_stream.__iter__.return_value = iter(chunks)
    # MagicMock's __exit__ returns a truthy mock by default, which would swallow errors.
    sdk_stream.__exit__.return_value = None
    return client


def start_stream(client: MagicMock) -> ReplyStream:
    return stream_messages(
        client, MESSAGES, model="m", max_tokens=50, reasoning_effort="low", verbosity="high"
    )


def test_stream_gives_the_text_then_the_reply() -> None:
    chunks = [text_chunk(""), text_chunk("Hel"), text_chunk("lo"), text_chunk(None, "stop")]
    stream = start_stream(streaming_client(*chunks, USAGE_CHUNK))
    assert list(stream) == ["Hel", "lo"]
    assert stream.reply == Reply("Hello", "stop", 31, 30, 1.81e-05)


def test_stream_sends_our_settings() -> None:
    client = streaming_client()
    start_stream(client)
    client.chat.completions.create.assert_called_once_with(
        model="m",
        messages=MESSAGES,
        max_tokens=50,
        verbosity="high",
        extra_body={"reasoning": {"effort": "low"}},
        stream=True,
        stream_options={"include_usage": True},
    )


def test_reply_is_not_available_early() -> None:
    stream = start_stream(streaming_client(text_chunk("Hello")))
    with pytest.raises(RuntimeError, match="whole stream"):
        _ = stream.reply


@pytest.mark.parametrize(
    ("last_reason", "expected"), [("stop", "stop"), ("length", "length"), (None, "incomplete")]
)
def test_stream_reports_why_it_ended(last_reason: str | None, expected: str) -> None:
    stream = start_stream(streaming_client(text_chunk("Hi", last_reason)))
    list(stream)
    assert stream.reply == Reply("Hi", expected, 0, 0, None)


def test_empty_stream_raises() -> None:
    with pytest.raises(EmptyAnswerError, match="length"):
        list(start_stream(streaming_client(text_chunk(None, "length"), USAGE_CHUNK)))


def test_connection_is_closed_when_reading_stops_early() -> None:
    client = streaming_client(text_chunk("Hel"), text_chunk("lo"))
    iterator = iter(start_stream(client))
    sdk_stream = client.chat.completions.create.return_value

    assert next(iterator) == "Hel"
    sdk_stream.__exit__.assert_not_called()

    del iterator  # nobody holds the generator any more, as when Streamlit stops a run
    sdk_stream.__exit__.assert_called_once()
