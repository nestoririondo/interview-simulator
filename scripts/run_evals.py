"""Run all 5 fit-analysis prompt variants live through DeepEval and write evals/results.md.

Usage:
    uv run python -m scripts.run_evals
"""

from pathlib import Path

from evals.dataset import load_eval_cases
from evals.judge import JUDGE_MODEL, OpenRouterJudge
from evals.runner import (
    DEFAULT_MODEL,
    CaseResult,
    evaluate_variant,
    format_results_markdown,
)
from interview_sim.config import load_canary, load_settings
from interview_sim.llm.client import create_client
from interview_sim.prompts.fit_analysis import FitAnalysisVariant

DEFAULT_OUTPUT = Path("evals/results.md")


def main() -> None:
    client = create_client(load_settings())
    canary = load_canary()
    cases = load_eval_cases()
    judge = OpenRouterJudge(model=JUDGE_MODEL, client=client)

    all_results: list[CaseResult] = []
    for variant in FitAnalysisVariant:
        print(f"Evaluating variant: {variant} ({len(cases)} cases)...", flush=True)
        all_results.extend(evaluate_variant(client, judge, variant, cases, canary=canary))

    report = format_results_markdown(
        all_results,
        judge.costs,
        model=DEFAULT_MODEL,
        judge_model=judge.get_model_name(),
    )
    DEFAULT_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUTPUT.write_text(report, encoding="utf-8")
    print(f"\nSaved report to {DEFAULT_OUTPUT}\n")
    print(report)


if __name__ == "__main__":
    main()
