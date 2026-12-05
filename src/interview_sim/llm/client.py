"""Sends chat messages to OpenRouter using the openai SDK."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Literal, get_args

from openai import OpenAI, Stream
from openai.types import CompletionUsage
from openai.types.chat import ChatCompletionChunk, ChatCompletionMessageParam
from pydantic import BaseModel, ValidationError

from interview_sim.config import Settings

BASE_URL = "https://openrouter.ai/api/v1"
TIMEOUT_SECONDS = 60

Verbosity = Literal["low", "medium", "high"]
VERBOSITIES: list[Verbosity] = list(get_args(Verbosity))


class EmptyAnswerError(Exception):
    """The model returned no text."""


class InvalidAnswerError(Exception):
    """The model's JSON did not match the expected schema."""


@dataclass(frozen=True)
class Reply:
    text: str
    finish_reason: str
    prompt_tokens: int
    completion_tokens: int
    cost: float | None


@dataclass(frozen=True)
class StructuredReply[T: BaseModel]:
    """A validated Pydantic answer paired with the underlying token usage and cost."""

    value: T
    reply: Reply


def create_client(settings: Settings) -> OpenAI:
    return OpenAI(
        base_url=BASE_URL,
        api_key=settings.openrouter_api_key,
        timeout=TIMEOUT_SECONDS,
        # The SDK retries twice by default. ADR 0005: no automatic retry.
        max_retries=0,
    )


def send_messages(
    client: OpenAI,
    messages: Sequence[ChatCompletionMessageParam],
    *,
    model: str,
    max_tokens: int,
    reasoning_effort: str,
) -> Reply:
    response = client.chat.completions.create(
        model=model,
        messages=list(messages),
        max_tokens=max_tokens,
        # "reasoning" is OpenRouter's own field, so the SDK has no parameter for it.
        extra_body={"reasoning": {"effort": reasoning_effort}},
    )
    choice = response.choices[0]
    return _build_reply(choice.message.content, choice.finish_reason, response.usage)


def send_structured_reply[T: BaseModel](
    client: OpenAI,
    messages: Sequence[ChatCompletionMessageParam],
    output: type[T],
    *,
    model: str,
    max_tokens: int,
    reasoning_effort: str,
    verbosity: Verbosity,
) -> StructuredReply[T]:
    """Ask for JSON matching `output` and return both the validated model and its usage/cost."""
    response = client.chat.completions.create(
        model=model,
        messages=list(messages),
        max_tokens=max_tokens,
        verbosity=verbosity,
        # strict: the provider only produces JSON that fits the schema.
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": output.__name__,
                "strict": True,
                "schema": output.model_json_schema(),
            },
        },
        extra_body={"reasoning": {"effort": reasoning_effort}},
    )
    choice = response.choices[0]
    reply = _build_reply(choice.message.content, choice.finish_reason, response.usage)
    # Still checked: max_tokens can cut the JSON off, and some providers ignore the schema.
    try:
        value = output.model_validate_json(reply.text)
    except ValidationError as error:
        raise InvalidAnswerError(
            f"The model's answer did not match {output.__name__} "
            f"(finish_reason: {reply.finish_reason}). If it is 'length', raise max_tokens."
        ) from error
    return StructuredReply(value=value, reply=reply)


def send_structured[T: BaseModel](
    client: OpenAI,
    messages: Sequence[ChatCompletionMessageParam],
    output: type[T],
    *,
    model: str,
    max_tokens: int,
    reasoning_effort: str,
    verbosity: Verbosity,
) -> T:
    """Ask for JSON that follows the schema of `output`, and return it checked (ADR 0005)."""
    return send_structured_reply(
        client,
        messages,
        output,
        model=model,
        max_tokens=max_tokens,
        reasoning_effort=reasoning_effort,
        verbosity=verbosity,
    ).value


class ReplyStream:
    """Loop over it to get the text piece by piece. Afterwards, `reply` has the full result."""

    def __init__(self, stream: Stream[ChatCompletionChunk]) -> None:
        self._stream = stream
        self._reply: Reply | None = None

    def __iter__(self) -> Iterator[str]:
        pieces: list[str] = []
        finish_reason = "incomplete"  # kept if the stream ends without giving a reason
        usage: CompletionUsage | None = None

        with self._stream:
            for chunk in self._stream:
                usage = chunk.usage or usage
                # The last chunk may carry only the usage, with an empty list of choices.
                for choice in chunk.choices:
                    finish_reason = choice.finish_reason or finish_reason
                    if choice.delta.content:
                        pieces.append(choice.delta.content)
                        yield choice.delta.content

        self._reply = _build_reply("".join(pieces), finish_reason, usage)

    @property
    def reply(self) -> Reply:
        if self._reply is None:
            raise RuntimeError("Read the whole stream before asking for the reply.")
        return self._reply


def stream_messages(
    client: OpenAI,
    messages: Sequence[ChatCompletionMessageParam],
    *,
    model: str,
    max_tokens: int,
    reasoning_effort: str,
    verbosity: Verbosity,
) -> ReplyStream:
    stream = client.chat.completions.create(
        model=model,
        messages=list(messages),
        max_tokens=max_tokens,
        verbosity=verbosity,
        extra_body={"reasoning": {"effort": reasoning_effort}},
        stream=True,
        stream_options={"include_usage": True},
    )
    return ReplyStream(stream)


def _build_reply(text: str | None, finish_reason: str, usage: CompletionUsage | None) -> Reply:
    if not text:
        raise EmptyAnswerError(
            f"The model returned no text (finish_reason: {finish_reason}). "
            "If it is 'length', raise max_tokens."
        )
    # "cost" is also OpenRouter's own field, so it lands in model_extra.
    extra = (usage.model_extra or {}) if usage else {}
    return Reply(
        text=text,
        finish_reason=finish_reason,
        prompt_tokens=usage.prompt_tokens if usage else 0,
        completion_tokens=usage.completion_tokens if usage else 0,
        cost=extra.get("cost"),
    )
