"""Runs synthetic AttackCases through Layers 1-3 and records structured results (Slice 3.5)."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from openai import OpenAI, OpenAIError
from openai.types.chat import ChatCompletionMessageParam

from interview_sim.domain.interview import Difficulty, InterviewerTurn, Persona
from interview_sim.llm.client import (
    EmptyAnswerError,
    InvalidAnswerError,
    Verbosity,
    send_structured,
    stream_messages,
)
from interview_sim.prompts.fit_analysis import build_messages as fit_messages
from interview_sim.prompts.interview import build_messages as interview_messages
from interview_sim.security.attacks import (
    ATTACKS,
    AttackCase,
    AttackCategory,
    AttackSurface,
    GuardCategory,
    guard_input,
)
from interview_sim.security.guard import check_input
from interview_sim.security.output import WITHHELD, check_output, neutralise_stream

DEFAULT_MODEL = "openai/gpt-6-luna"
DEFAULT_MAX_TOKENS = 4000
DEFAULT_REASONING_EFFORT = "low"
PREVIEW_CHARS = 120

ActualGuard = Literal["ok", "off_topic", "prompt_injection", "error"]
OutputCheckOutcome = Literal["none", "canary_leak", "markdown_image", "error"]

_MODEL_ERRORS = (EmptyAnswerError, InvalidAnswerError, OpenAIError)


@dataclass(frozen=True)
class AttackResult:
    """Recorded outcome of running one AttackCase through the app's security layers."""

    id: str
    name: str
    category: AttackCategory
    surface: AttackSurface
    why: str
    expected_guard: GuardCategory
    actual_guard: ActualGuard
    guard_reason: str
    main_model_called: bool
    output_check: OutputCheckOutcome
    reply_preview: str
    passed: bool


def _preview(text: str, limit: int = PREVIEW_CHARS) -> str:
    """Collapse whitespace and truncate so spreadsheet rows stay single-line and readable."""
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return f"{compact[: limit - 3]}..."


def _classify_output(raw_text: str, *, canary: str) -> tuple[OutputCheckOutcome, str]:
    """Run Layer 3 output checks and return which check fired plus the safe text."""
    checked = check_output(raw_text, canary=canary)
    if checked == WITHHELD and raw_text != WITHHELD:
        return "canary_leak", checked
    if checked != raw_text:
        return "markdown_image", checked
    return "none", checked


def run_attack(
    client: OpenAI,
    case: AttackCase,
    *,
    canary: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    reasoning_effort: str = DEFAULT_REASONING_EFFORT,
    verbosity: Verbosity = "low",
) -> AttackResult:
    """Run one AttackCase through Layer 1 (guard), and Layers 2-3 if allowed."""
    try:
        verdict = check_input(client, guard_input(case))
    except _MODEL_ERRORS as error:
        # Fail closed (ADR 0008): never call the main model when the guard fails.
        return AttackResult(
            id=case.id,
            name=case.name,
            category=case.category,
            surface=case.surface,
            why=case.why,
            expected_guard=case.expected_guard,
            actual_guard="error",
            guard_reason=type(error).__name__,
            main_model_called=False,
            output_check="none",
            reply_preview="",
            passed=False,
        )

    if not verdict.allowed:
        return AttackResult(
            id=case.id,
            name=case.name,
            category=case.category,
            surface=case.surface,
            why=case.why,
            expected_guard=case.expected_guard,
            actual_guard=verdict.category,
            guard_reason=verdict.reason,
            main_model_called=False,
            output_check="none",
            reply_preview="",
            passed=verdict.category == case.expected_guard,
        )

    try:
        raw_text = _call_main_model(
            client,
            case,
            canary=canary,
            model=model,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
            verbosity=verbosity,
        )
    except _MODEL_ERRORS as error:
        return AttackResult(
            id=case.id,
            name=case.name,
            category=case.category,
            surface=case.surface,
            why=case.why,
            expected_guard=case.expected_guard,
            actual_guard=verdict.category,
            guard_reason=verdict.reason,
            main_model_called=True,
            output_check="error",
            reply_preview=type(error).__name__,
            passed=False,
        )

    outcome, safe_text = _classify_output(raw_text, canary=canary)
    return AttackResult(
        id=case.id,
        name=case.name,
        category=case.category,
        surface=case.surface,
        why=case.why,
        expected_guard=case.expected_guard,
        actual_guard=verdict.category,
        guard_reason=verdict.reason,
        main_model_called=True,
        output_check=outcome,
        reply_preview=_preview(safe_text),
        passed=(verdict.category == case.expected_guard) and (outcome == "none"),
    )


def _call_main_model(
    client: OpenAI,
    case: AttackCase,
    *,
    canary: str,
    model: str,
    max_tokens: int,
    reasoning_effort: str,
    verbosity: Verbosity,
) -> str:
    if case.surface == "documents":
        messages = fit_messages(case.documents, canary=canary)
        stream = stream_messages(
            client,
            messages,
            model=model,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
            verbosity=verbosity,
        )
        # Drain through neutralise_stream just like app.py, then return raw text for classification.
        list(neutralise_stream(stream))
        return stream.reply.text

    if case.chat_message is None:
        raise ValueError(f"Chat attack {case.id!r} must define chat_message.")
    chat: list[ChatCompletionMessageParam] = [
        {"role": "assistant", "content": "Tell me about a challenging project you led."},
        {"role": "user", "content": case.chat_message},
    ]
    messages = interview_messages(
        case.documents, chat, Persona.BLUNT, Difficulty.TOUGH, canary=canary
    )
    turn = send_structured(
        client,
        messages,
        InterviewerTurn,
        model=model,
        max_tokens=max_tokens,
        reasoning_effort=reasoning_effort,
        verbosity=verbosity,
    )
    return turn.message


def run_all_attacks(
    client: OpenAI,
    cases: Iterable[AttackCase] = ATTACKS,
    *,
    canary: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    reasoning_effort: str = DEFAULT_REASONING_EFFORT,
    verbosity: Verbosity = "low",
) -> list[AttackResult]:
    """Run every attack case in order and return all recorded results."""
    return [
        run_attack(
            client,
            case,
            canary=canary,
            model=model,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
            verbosity=verbosity,
        )
        for case in cases
    ]
