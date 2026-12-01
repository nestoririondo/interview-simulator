"""Sends chat messages to OpenRouter using the openai SDK."""

from collections.abc import Sequence
from dataclasses import dataclass

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

from interview_sim.config import Settings

BASE_URL = "https://openrouter.ai/api/v1"


class EmptyAnswerError(Exception):
    """The model returned no text."""


@dataclass(frozen=True)
class Reply:
    text: str
    finish_reason: str
    prompt_tokens: int
    completion_tokens: int
    cost: float | None


def create_client(settings: Settings) -> OpenAI:
    return OpenAI(base_url=BASE_URL, api_key=settings.openrouter_api_key)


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
    text = choice.message.content
    if not text:
        raise EmptyAnswerError(
            f"The model returned no text (finish_reason: {choice.finish_reason}). "
            "If it is 'length', raise max_tokens."
        )

    usage = response.usage
    # "cost" is also OpenRouter's own field, so it lands in model_extra.
    extra = (usage.model_extra or {}) if usage else {}
    return Reply(
        text=text,
        finish_reason=choice.finish_reason,
        prompt_tokens=usage.prompt_tokens if usage else 0,
        completion_tokens=usage.completion_tokens if usage else 0,
        cost=extra.get("cost"),
    )
