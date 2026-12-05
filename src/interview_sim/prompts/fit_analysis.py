"""Builds the messages that ask the model for a fit analysis."""

from openai.types.chat import ChatCompletionMessageParam

from interview_sim.domain.documents import Documents
from interview_sim.prompts.loader import render_prompt
from interview_sim.security.delimiters import escape_tags

DOCUMENT_TAGS = ("job_description", "cv")


def build_messages(
    documents: Documents, *, canary: str, variant: str = "zero_shot"
) -> list[ChatCompletionMessageParam]:
    # Every fit-analysis variant shares the same defensive rules so Phase 4 variants inherit them.
    system = (
        f"{render_prompt(f'fit_analysis/system/{variant}')}\n\n"
        f"{render_prompt('security/defensive_rules', canary=canary)}"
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
