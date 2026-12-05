"""A cheap classifier call that checks untrusted input before the main model sees it (ADR 0008)."""

from typing import Literal

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam
from pydantic import BaseModel, ConfigDict, Field

from interview_sim.llm.client import StructuredReply, send_structured_reply
from interview_sim.prompts.loader import render_prompt
from interview_sim.security.delimiters import wrap_untrusted

# Pinned, not taken from the developer sidebar: the guard's cost must not grow with the main model.
GUARD_MODEL = "openai/gpt-6-luna"
GUARD_MAX_TOKENS = 200
GUARD_REASONING_EFFORT = "low"

# As with Scorecard, the docstring and field descriptions go into the JSON schema the model reads.


class GuardVerdict(BaseModel):
    """Your classification of the input."""

    model_config = ConfigDict(extra="forbid")  # strict mode needs "additionalProperties": false

    category: Literal["ok", "off_topic", "prompt_injection"] = Field(
        description="ok for legitimate interview material, otherwise why it is blocked."
    )
    reason: str = Field(description="One short, polite sentence to show the user if blocked.")

    # Derived in code instead of asked for, so the model cannot answer allowed=true together with
    # category=prompt_injection. Properties are not fields, so they stay out of the schema.
    @property
    def allowed(self) -> bool:
        return self.category == "ok"


def build_messages(text: str) -> list[ChatCompletionMessageParam]:
    return [
        {"role": "system", "content": render_prompt("security/guard_system")},
        {"role": "user", "content": wrap_untrusted("input", text)},
    ]


def check_input_reply(client: OpenAI, text: str) -> StructuredReply[GuardVerdict]:
    """Classify `text` and return both the verdict and its usage/cost (ADR 0008)."""
    return send_structured_reply(
        client,
        build_messages(text),
        GuardVerdict,
        model=GUARD_MODEL,
        max_tokens=GUARD_MAX_TOKENS,
        reasoning_effort=GUARD_REASONING_EFFORT,
        verbosity="low",
    )


def check_input(client: OpenAI, text: str) -> GuardVerdict:
    """Classify `text`. Errors are raised, not swallowed: the caller fails closed (ADR 0008)."""
    return check_input_reply(client, text).value
