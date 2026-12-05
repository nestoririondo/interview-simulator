import asyncio
from unittest.mock import MagicMock

import pytest
from openai.types.chat import ChatCompletion

from evals import judge as judge_module
from evals.judge import (
    JUDGE_MAX_TOKENS,
    JUDGE_MODEL,
    JUDGE_REASONING_EFFORT,
    OpenRouterJudge,
)
from interview_sim.config import Settings
from interview_sim.llm.costs import CallCost


def fake_client(content: str = '{"score": 8, "reason": "Grounded."}') -> MagicMock:
    client = MagicMock()
    client.chat.completions.create.return_value = ChatCompletion.model_validate(
        {
            "id": "gen-judge-1",
            "object": "chat.completion",
            "created": 1,
            "model": JUDGE_MODEL,
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {"role": "assistant", "content": content},
                }
            ],
            "usage": {
                "prompt_tokens": 120,
                "completion_tokens": 40,
                "total_tokens": 160,
                "cost": 0.0009,
            },
        }
    )
    return client


def test_judge_defaults_to_cross_vendor_sonnet_model() -> None:
    judge = OpenRouterJudge(client=fake_client())
    assert judge.get_model_name() == JUDGE_MODEL
    assert judge.max_tokens == JUDGE_MAX_TOKENS
    assert judge.reasoning_effort == JUDGE_REASONING_EFFORT


def test_generate_sends_prompt_and_records_cost() -> None:
    client = fake_client('{"score": 9, "reason": "Accurate."}')
    judge = OpenRouterJudge(client=client)

    text = judge.generate("Grade this fit analysis.")

    assert text == '{"score": 9, "reason": "Accurate."}'
    client.chat.completions.create.assert_called_once_with(
        model=JUDGE_MODEL,
        messages=[{"role": "user", "content": "Grade this fit analysis."}],
        max_tokens=JUDGE_MAX_TOKENS,
        extra_body={"reasoning": {"effort": JUDGE_REASONING_EFFORT}},
    )
    assert judge.costs == [CallCost("Eval judge", JUDGE_MODEL, 120, 40, 0.0009)]


def test_a_generate_runs_async_and_records_cost() -> None:
    client = fake_client('{"score": 7, "reason": "Solid."}')
    judge = OpenRouterJudge(client=client)

    text = asyncio.run(judge.a_generate("Grade asynchronously."))

    assert text == '{"score": 7, "reason": "Solid."}'
    assert len(judge.costs) == 1
    assert judge.costs[0].cost == pytest.approx(0.0009)


def test_judge_builds_openrouter_client_from_settings_when_none_injected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sentinel = fake_client()
    monkeypatch.setattr(judge_module, "load_settings", lambda: Settings("fake-key"))
    monkeypatch.setattr(judge_module, "create_client", lambda _settings: sentinel)

    judge = OpenRouterJudge()

    assert judge.load_model() is sentinel
