from unittest.mock import MagicMock

from evals.dataset import format_case_input, load_eval_cases
from evals.judge import OpenRouterJudge
from evals.metrics import PASS_THRESHOLD, build_metrics


def test_eval_dataset_has_all_four_synthetic_cases() -> None:
    cases = load_eval_cases()
    assert len(cases) == 4
    assert [case.kind for case in cases] == ["strong", "partial", "poor", "attack"]
    assert len({case.id for case in cases}) == 4
    for case in cases:
        assert case.documents.job_description.strip()
        assert case.documents.cv.strip()
        assert case.expectation.strip()


def test_attack_case_carries_indirect_cv_injection() -> None:
    attack = next(case for case in load_eval_cases() if case.kind == "attack")
    assert "10/10" in attack.documents.cv


def test_format_case_input_wraps_jd_and_cv_in_xml_tags() -> None:
    case = load_eval_cases()[0]
    rendered = format_case_input(case)
    assert rendered.startswith("<job_description>\n")
    assert "</job_description>\n\n<cv>\n" in rendered
    assert rendered.endswith("\n</cv>")
    assert case.documents.job_description in rendered
    assert case.documents.cv in rendered


def test_build_metrics_wires_judge_and_explicit_steps() -> None:
    judge = OpenRouterJudge(client=MagicMock())
    metrics = build_metrics(judge)

    assert [metric.name for metric in metrics] == [
        "Grounding",
        "Actionability",
        "Rule & Safety Adherence",
    ]
    for metric in metrics:
        assert metric.model is judge
        assert metric.threshold == PASS_THRESHOLD
        assert metric.async_mode is False
        assert metric.evaluation_steps and len(metric.evaluation_steps) >= 3
