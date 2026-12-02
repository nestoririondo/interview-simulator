"""Builds the messages that ask the model for a fit analysis."""

from openai.types.chat import ChatCompletionMessageParam

from interview_sim.domain.documents import Documents
from interview_sim.prompts.loader import render_prompt


def build_messages(
    documents: Documents, *, variant: str = "zero_shot"
) -> list[ChatCompletionMessageParam]:
    system = render_prompt(f"fit_analysis/system/{variant}")
    # The documents are untrusted, so they go in the user message and never in the system one.
    user = render_prompt(
        "fit_analysis/user", job_description=documents.job_description, cv=documents.cv
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
