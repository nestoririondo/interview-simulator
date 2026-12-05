import pytest

from interview_sim.llm.client import Reply
from interview_sim.llm.costs import CallCost, SessionTotals, format_usd, session_totals


def test_call_cost_from_reply_and_total_tokens() -> None:
    reply = Reply("Hi", "stop", prompt_tokens=120, completion_tokens=45, cost=0.0015)
    entry = CallCost.from_reply("Fit analysis", "openai/gpt-6-luna", reply)
    assert entry == CallCost("Fit analysis", "openai/gpt-6-luna", 120, 45, 0.0015)
    assert entry.total_tokens == 165


def test_session_totals_empty() -> None:
    totals = session_totals([])
    assert totals == SessionTotals(
        calls=0, prompt_tokens=0, completion_tokens=0, cost=0.0, missing_cost_calls=0
    )
    assert totals.total_tokens == 0


def test_session_totals_sums_tokens_and_known_costs() -> None:
    calls = [
        CallCost("Guard", "openai/gpt-6-luna", 100, 20, 0.0002),
        CallCost("Fit analysis", "anthropic/claude-sonnet-5.5", 500, 300, 0.0045),
    ]
    totals = session_totals(calls)
    assert totals.calls == 2
    assert totals.prompt_tokens == 600
    assert totals.completion_tokens == 320
    assert totals.total_tokens == 920
    assert totals.cost == pytest.approx(0.0047)
    assert totals.missing_cost_calls == 0


def test_session_totals_tracks_missing_cost_calls() -> None:
    calls = [
        CallCost("Guard", "openai/gpt-6-luna", 100, 20, None),
        CallCost("Fit analysis", "openai/gpt-6-luna", 500, 250, 0.0020),
    ]
    totals = session_totals(calls)
    assert totals.cost == pytest.approx(0.0020)
    assert totals.missing_cost_calls == 1


def test_session_totals_when_all_costs_missing() -> None:
    calls = [CallCost("Guard", "openai/gpt-6-luna", 100, 20, None)]
    totals = session_totals(calls)
    assert totals.cost is None
    assert totals.missing_cost_calls == 1


@pytest.mark.parametrize(
    ("cost", "incomplete", "expected"),
    [
        (None, False, "n/a"),
        (None, True, "n/a"),
        (0.0, False, "$0.0000"),
        (1.81e-05, False, "<$0.0001"),
        (1.81e-05, True, "<$0.0001+"),
        (0.0047, False, "$0.0047"),
        (0.0047, True, "$0.0047+"),
    ],
)
def test_format_usd(cost: float | None, incomplete: bool, expected: str) -> None:
    assert format_usd(cost, incomplete=incomplete) == expected
