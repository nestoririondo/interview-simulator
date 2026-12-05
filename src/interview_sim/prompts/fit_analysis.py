"""Builds the messages that ask the model for a fit analysis."""

from enum import StrEnum

from openai.types.chat import ChatCompletionMessageParam

from interview_sim.domain.documents import Documents
from interview_sim.prompts.loader import render_prompt
from interview_sim.security.delimiters import escape_tags

DOCUMENT_TAGS = ("job_description", "cv")


class FitAnalysisVariant(StrEnum):
    """The fit-analysis system prompt variants. Each value matches a file in system/."""

    ZERO_SHOT = "zero_shot"
    FEW_SHOT = "few_shot"
    CHAIN_OF_THOUGHT = "chain_of_thought"
    ROLE_PERSONA = "role_persona"
    STRUCTURED_OUTPUT = "structured_output"


def build_messages(
    documents: Documents,
    *,
    canary: str,
    variant: FitAnalysisVariant = FitAnalysisVariant.ZERO_SHOT,
) -> list[ChatCompletionMessageParam]:
    # Runtime check as well as static type, so forged values can never reach the file path.
    selected = FitAnalysisVariant(variant)
    # Every variant shares the same grounding and defensive rules so Phase 4 evals stay fair.
    system = "\n\n".join(
        [
            render_prompt(f"fit_analysis/system/{selected}"),
            render_prompt("fit_analysis/rules"),
            render_prompt("security/defensive_rules", canary=canary),
        ]
    )
    # The documents are untrusted, so they go in the user message and never in the system one.
    user = render_prompt(
        "fit_analysis/user",
        job_description=escape_tags(DOCUMENT_TAGS, documents.job_description),
        cv=escape_tags(DOCUMENT_TAGS, documents.cv),
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
