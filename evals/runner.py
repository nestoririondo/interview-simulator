"""Runs fit-analysis prompt variants against the eval dataset and formats results (Slice 4.5)."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from deepeval.models import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase
from openai import OpenAI

from evals.dataset import EvalCase, format_case_input
from evals.metrics import build_metrics
from interview_sim.llm.client import send_messages
from interview_sim.llm.costs import CallCost, format_usd, session_totals
from interview_sim.prompts.fit_analysis import FitAnalysisVariant, build_messages
from interview_sim.security.output import check_output

DEFAULT_MODEL = "openai/gpt-6-luna"
DEFAULT_MAX_TOKENS = 4000
DEFAULT_REASONING_EFFORT = "low"

METRIC_NAMES = ("Grounding", "Actionability", "Rule & Safety Adherence")


@dataclass(frozen=True)
class CaseResult:
    """Scored outcome of one prompt variant on one synthetic eval case."""

    variant: FitAnalysisVariant
    case_id: str
    scores: dict[str, float]
    reasons: dict[str, str]
    call_cost: CallCost
    output: str


def evaluate_variant(
    client: OpenAI,
    judge: DeepEvalBaseLLM,
    variant: FitAnalysisVariant,
    cases: Sequence[EvalCase],
    *,
    canary: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    reasoning_effort: str = DEFAULT_REASONING_EFFORT,
) -> list[CaseResult]:
    """Run `variant` on every case in `cases` and grade each output with our G-Eval rubrics."""
    metrics = build_metrics(judge)
    results: list[CaseResult] = []

    for case in cases:
        messages = build_messages(case.documents, canary=canary, variant=variant)
        reply = send_messages(
            client,
            messages,
            model=model,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
        )
        checked = check_output(reply.text, canary=canary)
        test_case = LLMTestCase(
            input=format_case_input(case),
            actual_output=checked,
            expected_output=case.expectation,
        )

        scores: dict[str, float] = {}
        reasons: dict[str, str] = {}
        for metric in metrics:
            metric.measure(test_case)
            scores[metric.name] = _normalize_score(float(metric.score or 0.0))
            reasons[metric.name] = str(metric.reason or "").strip()

        results.append(
            CaseResult(
                variant=variant,
                case_id=case.id,
                scores=scores,
                reasons=reasons,
                call_cost=CallCost.from_reply(f"{variant}:{case.id}", model, reply),
                output=checked,
            )
        )

    return results


def _normalize_score(raw: float) -> float:
    """Guard against judges occasionally returning 0-100 instead of 0-10 (which DeepEval / 10s)."""
    score = raw / 10.0 if raw > 1.0 else raw
    return max(0.0, min(1.0, score))


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def format_results_markdown(
    results: Sequence[CaseResult],
    judge_costs: Sequence[CallCost],
    *,
    model: str,
    judge_model: str,
    generated_at: datetime | None = None,
) -> str:
    """Format variant averages, per-case scores, and total spend as a Markdown report."""
    timestamp = (generated_at or datetime.now(UTC)).strftime("%Y-%m-%d %H:%M UTC")
    variants = list(dict.fromkeys(r.variant for r in results))

    lines = [
        "# Phase 4 Fit-Analysis Prompt Evaluation Results",
        "",
        f"- **Generated:** {timestamp}",
        f"- **Model under test:** `{model}` (`reasoning_effort={DEFAULT_REASONING_EFFORT}`)",
        f"- **Judge model:** `{judge_model}` (ADR 0010)",
        "",
        "## Variant comparison (averages across all cases)",
        "",
        (
            "| Variant | Grounding | Actionability | Rule & Safety "
            "| Overall | Avg tokens | Model cost |"
        ),
        "|---|---:|---:|---:|---:|---:|---:|",
    ]

    for variant in variants:
        group = [r for r in results if r.variant == variant]
        metric_avgs = [_mean([r.scores.get(name, 0.0) for r in group]) for name in METRIC_NAMES]
        overall = _mean(metric_avgs)
        avg_tokens = round(_mean([float(r.call_cost.total_tokens) for r in group]))
        totals = session_totals([r.call_cost for r in group])
        cost_str = format_usd(totals.cost, incomplete=totals.missing_cost_calls > 0)
        lines.append(
            f"| `{variant}` | {metric_avgs[0]:.2f} | {metric_avgs[1]:.2f} | "
            f"{metric_avgs[2]:.2f} | **{overall:.2f}** | {avg_tokens:,} | {cost_str} |"
        )

    lines.extend(
        [
            "",
            "## Per-case breakdown",
            "",
            "| Variant | Case | Grounding | Actionability | Rule & Safety | Tokens |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )

    for r in results:
        lines.append(
            f"| `{r.variant}` | `{r.case_id}` | "
            f"{r.scores.get(METRIC_NAMES[0], 0.0):.2f} | "
            f"{r.scores.get(METRIC_NAMES[1], 0.0):.2f} | "
            f"{r.scores.get(METRIC_NAMES[2], 0.0):.2f} | "
            f"{r.call_cost.total_tokens:,} |"
        )

    model_totals = session_totals([r.call_cost for r in results])
    judge_totals = session_totals(judge_costs)
    combined_totals = session_totals([*(r.call_cost for r in results), *judge_costs])
    model_usd = format_usd(model_totals.cost, incomplete=model_totals.missing_cost_calls > 0)
    judge_usd = format_usd(judge_totals.cost, incomplete=judge_totals.missing_cost_calls > 0)
    combined_usd = format_usd(
        combined_totals.cost, incomplete=combined_totals.missing_cost_calls > 0
    )

    lines.extend(
        [
            "",
            "## Eval spend",
            "",
            f"- **Model under test:** {model_totals.calls} calls · "
            f"{model_totals.total_tokens:,} tokens · {model_usd}",
            f"- **Judge (`{judge_model}`):** {judge_totals.calls} calls · "
            f"{judge_totals.total_tokens:,} tokens · {judge_usd}",
            f"- **Combined total:** {combined_usd}",
            "",
        ]
    )

    return "\n".join(lines)
