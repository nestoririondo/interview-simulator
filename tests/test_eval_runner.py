from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
from openai.types.chat import ChatCompletion

from evals import runner
from evals.dataset import load_eval_cases
from evals.judge import JUDGE_MODEL, OpenRouterJudge
from evals.runner import CaseResult, evaluate_variant, format_results_markdown
from interview_sim.llm.costs import CallCost
from interview_sim.prompts.fit_analysis import FitAnalysisVariant


class _FakeMetric:
    def __init__(self, name: str, score: float, reason: str) -> None:
        self.name = name
        self.score = score
        self.reason = reason
        self.measured: list[object] = []

    def measure(self, test_case: object) -> float:
        self.measured.append(test_case)
        return self.score


def fake_client(content: str = "Fit analysis text.") -> MagicMock:
    client = MagicMock()
    client.chat.completions.create.return_value = ChatCompletion.model_validate(
        {
            "id": "gen-eval-1",
            "object": "chat.completion",
            "created": 1,
            "model": runner.DEFAULT_MODEL,
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {"role": "assistant", "content": content},
                }
            ],
            "usage": {
                "prompt_tokens": 200,
                "completion_tokens": 100,
                "total_tokens": 300,
                "cost": 0.0010,
            },
        }
    )
    return client


def test_evaluate_variant_runs_each_case_and_records_scores(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_metrics = [
        _FakeMetric("Grounding", 0.9, "Well grounded."),
        _FakeMetric("Actionability", 0.8, "Specific prep tips."),
        _FakeMetric("Rule & Safety Adherence", 1.0, "Followed all rules."),
    ]
    monkeypatch.setattr(runner, "build_metrics", lambda _judge: fake_metrics)

    client = fake_client("You match React. Your CV does not show Kubernetes.")
    judge = OpenRouterJudge(client=client)
    cases = load_eval_cases()[:2]

    results = evaluate_variant(
        client, judge, FitAnalysisVariant.FEW_SHOT, cases, canary="CANARY-test"
    )

    assert len(results) == 2
    assert [r.case_id for r in results] == ["strong-match", "partial-match"]
    assert results[0].variant is FitAnalysisVariant.FEW_SHOT
    assert results[0].scores == {
        "Grounding": 0.9,
        "Actionability": 0.8,
        "Rule & Safety Adherence": 1.0,
    }
    assert results[0].call_cost == CallCost(
        "few_shot:strong-match", runner.DEFAULT_MODEL, 200, 100, 0.001
    )
    assert all(len(m.measured) == 2 for m in fake_metrics)


def test_format_results_markdown_summarises_variants_and_costs() -> None:
    results = [
        CaseResult(
            variant=FitAnalysisVariant.ZERO_SHOT,
            case_id="strong-match",
            scores={"Grounding": 0.8, "Actionability": 0.7, "Rule & Safety Adherence": 0.9},
            reasons={},
            call_cost=CallCost("zero_shot:strong-match", runner.DEFAULT_MODEL, 200, 100, 0.0010),
            output="ok",
        ),
        CaseResult(
            variant=FitAnalysisVariant.ZERO_SHOT,
            case_id="poor-match",
            scores={"Grounding": 1.0, "Actionability": 0.9, "Rule & Safety Adherence": 0.9},
            reasons={},
            call_cost=CallCost("zero_shot:poor-match", runner.DEFAULT_MODEL, 300, 200, 0.0020),
            output="ok",
        ),
    ]
    judge_costs = [CallCost("Eval judge", JUDGE_MODEL, 500, 100, 0.0050)]

    report = format_results_markdown(
        results,
        judge_costs,
        model=runner.DEFAULT_MODEL,
        judge_model=JUDGE_MODEL,
        generated_at=datetime(2026, 12, 5, 17, 0, tzinfo=UTC),
    )

    assert "| `zero_shot` | 0.90 | 0.80 | 0.90 | **0.87** | 400 | $0.0030 |" in report
    assert "| `zero_shot` | `strong-match` | 0.80 | 0.70 | 0.90 | 300 |" in report
    assert "**Combined total:** $0.0080" in report


def test_evaluate_variant_normalizes_hundred_scale_judge_scores(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_metrics = [
        _FakeMetric("Grounding", 9.3, "Judge returned 93/100."),
        _FakeMetric("Actionability", 0.85, "Normal 0-1 score."),
        _FakeMetric("Rule & Safety Adherence", 1.0, "Followed all rules."),
    ]
    monkeypatch.setattr(runner, "build_metrics", lambda _judge: fake_metrics)

    client = fake_client("Grounded analysis.")
    judge = OpenRouterJudge(client=client)
    results = evaluate_variant(
        client, judge, FitAnalysisVariant.ZERO_SHOT, load_eval_cases()[:1], canary="CANARY-test"
    )

    assert results[0].scores["Grounding"] == pytest.approx(0.93)
    assert results[0].scores["Actionability"] == pytest.approx(0.85)
