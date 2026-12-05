"""Builds the messages that ask a neutral assessor for the scorecard."""

from collections.abc import Sequence

from openai.types.chat import ChatCompletionMessageParam

from interview_sim.domain.documents import Documents
from interview_sim.prompts.loader import render_prompt
from interview_sim.security.delimiters import escape_tags

SPEAKERS = {"assistant": "Interviewer", "user": "Candidate"}
SCORECARD_TAGS = ("job_description", "cv", "transcript")


def build_messages(
    documents: Documents, chat: Sequence[ChatCompletionMessageParam], *, canary: str
) -> list[ChatCompletionMessageParam]:
    """A new conversation, not the interviewer's: the assessor must not take on the persona."""
    system = (
        f"{render_prompt('scorecard/system')}\n\n"
        f"{render_prompt('security/defensive_rules', canary=canary)}"
    )
    user = render_prompt(
        "scorecard/user",
        job_description=escape_tags(SCORECARD_TAGS, documents.job_description),
        cv=escape_tags(SCORECARD_TAGS, documents.cv),
        transcript=escape_tags(SCORECARD_TAGS, transcript(chat)),
    )
    return [
        {"role": "system", "content": system},
        # The transcript is data to judge, so it goes in one user message as text, not as a
        # replay of assistant and user turns, which the model would continue as the interviewer.
        {"role": "user", "content": user},
    ]


def transcript(chat: Sequence[ChatCompletionMessageParam]) -> str:
    """The chat as plain text, one 'Speaker: text' block per message."""
    lines = [
        f"{SPEAKERS[message['role']]}: {message.get('content')}"
        for message in chat
        if message["role"] in SPEAKERS
    ]
    return "\n\n".join(lines)
