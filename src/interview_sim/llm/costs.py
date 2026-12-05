"""Tracks token usage and OpenRouter USD cost per call and across a session."""

from collections.abc import Sequence
from dataclasses import dataclass

from interview_sim.llm.client import Reply


@dataclass(frozen=True)
class CallCost:
    """Token usage and OpenRouter USD cost recorded for one model call."""

    label: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    cost: float | None

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    @classmethod
    def from_reply(cls, label: str, model: str, reply: Reply) -> "CallCost":
        return cls(
            label=label,
            model=model,
            prompt_tokens=reply.prompt_tokens,
            completion_tokens=reply.completion_tokens,
            cost=reply.cost,
        )


@dataclass(frozen=True)
class SessionTotals:
    """Aggregate token usage and USD cost across all calls in a session."""

    calls: int
    prompt_tokens: int
    completion_tokens: int
    cost: float | None
    missing_cost_calls: int

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


def session_totals(calls: Sequence[CallCost]) -> SessionTotals:
    """Sum token counts and known USD costs across `calls`."""
    if not calls:
        return SessionTotals(
            calls=0, prompt_tokens=0, completion_tokens=0, cost=0.0, missing_cost_calls=0
        )
    known_costs = [call.cost for call in calls if call.cost is not None]
    missing = len(calls) - len(known_costs)
    return SessionTotals(
        calls=len(calls),
        prompt_tokens=sum(call.prompt_tokens for call in calls),
        completion_tokens=sum(call.completion_tokens for call in calls),
        cost=sum(known_costs) if known_costs else None,
        missing_cost_calls=missing,
    )


def format_usd(cost: float | None, *, incomplete: bool = False) -> str:
    """Format a USD cost for the developer sidebar, handling tiny or missing values."""
    if cost is None:
        return "n/a"
    suffix = "+" if incomplete else ""
    if 0 < cost < 0.0001:
        return f"<$0.0001{suffix}"
    return f"${cost:.4f}{suffix}"
