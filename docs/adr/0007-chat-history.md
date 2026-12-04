# 0007. Chat history for the mock interview

**Status:** accepted, 2026-12-02. Decided in slice 2.1. Amended 2026-12-03: cap lowered to 4.

## Context

Phase 2 adds a mock interview chat. Chat Completions is stateless (ADR 0003): the model remembers
nothing between calls, so every turn must send whatever the model should know. The interviewer
needs the job description, the CV, its own earlier questions and the candidate's answers.

Sizes, at about 4 characters per token:

- The samples (JD plus CV) are about 1,200 tokens. The form allows up to 15,000 characters each, so
  the worst case is about 7,500 tokens.
- One turn (a question plus an answer) adds roughly 300 tokens, and up to about 430 with a
  maximum-length answer.
- Luna costs USD 0.10 per million input tokens and 0.50 per million output tokens. Sonnet 5.5 and
  Sol cost 20 times as much (ADR 0006).

## Options

### 1. How history reaches the model

- **Resend the full conversation every turn:** system prompt, JD and CV, then every question and
  answer so far.
  - Pros: simple, and the model sees exactly what the candidate saw, so follow-ups can refer to any
    earlier answer. Easy to test, because the message list is plain data in `session_state`.
  - Cons: input tokens grow with every turn, and the JD and CV are paid for again each time.
  - Cost on Luna: 6 questions with the samples send about 14,000 input tokens in total, about
    USD 0.0015. The worst case is the 20-turn safety limit with maximum-length documents and
    answers: the last request is about 16,000 tokens, and the whole interview sends about 240,000
    input tokens. That is about USD 0.03 including output. On Sonnet the same worst case is about
    USD 0.55.
- **Server-side state** (the Responses API's stored conversations, or a provider thread).
  - Pros: less to send each turn.
  - Cons: not available through Chat Completions on OpenRouter, hides the message roles this sprint
    is about, and would reverse ADR 0003.
- **Summarise earlier turns** into a short note and send that instead.
  - Pros: smaller requests in long chats.
  - Cons: an extra paid call per turn, and the summary can drop or distort what the candidate said.

**Recommendation:** resend the full conversation, because it is the only option that fits Chat
Completions and costs well under a cent per interview on Luna.

### 2. Length of the interview

- **No cap**, the model decides when to stop.
  - Pros: feels natural.
  - Cons: cost and context grow without limit, and a prompt injection could keep it going forever.
- **A fixed cap of about 6 to 8 questions, counted in code.**
  - Pros: bounded cost and context, a predictable demo, and the end does not depend on the model
    obeying the prompt.
  - Cons: a short interview may feel cut off, and the right number depends on the difficulty.
  - When the cap is hit: the code stops asking for questions, the interviewer sends a short closing
    message, the chat input is disabled, and the scorecard (slice 2.5) is generated.
- **A cap set in the developer sidebar.**
  - Pros: easy to experiment with.
  - Cons: one more setting to test, and it isn't a course requirement.

**Recommendation:** a fixed cap of 6 interviewer questions as a constant in code, because it keeps
the cost and the demo predictable, and 6 is enough to cover the must-haves of the sample job
description. Only the interviewer's questions count. Any turn the candidate starts (a
clarification, a follow-up, an off-script remark or anything else) doesn't count towards the 6.
After replying to such a turn, the interviewer steers back to the next interview question. The cap
stays a hard close after the 6th interviewer question.

### 3. Trimming history

- **No trimming:** always send the whole conversation.
  - Pros: nothing is lost, and follow-ups and the scorecard can use every answer.
  - Cons: requests grow with every turn.
- **Trim older turns** (keep the system prompt, JD and CV, and only the last few turns).
  - Pros: smaller requests in very long chats.
  - Cons: more code and tests, the interviewer may repeat a question it can no longer see, and the
    scorecard would need the full history anyway.
  - When it would matter: only without a cap, or if answers could be very long. Even at the 20-turn
    safety limit the worst case stays around 16,000 tokens per request, far below the models'
    context limits.

**Recommendation:** no trimming, because the cap already bounds the history and trimming would
only add code and lose context.

## Decision

Decided on 2026-12-02: I approved all three recommendations. Resend the full conversation every
turn, cap the interview at 6 interviewer questions (candidate-started turns don't count, with a
safety limit of about 20 turns in total), and don't trim history.

## Consequences

- The message list in `session_state` is the single source of truth. Each turn appends to it and
  sends all of it.
- Each interviewer reply needs a small structured field that marks it as a new question or another
  turn, because the code can't reliably count questions in free text.
- A safety limit of about 20 turns in total is needed, so candidate-started turns, which don't count
  towards the cap, can't grow cost and history without bound.
- Each candidate chat answer gets a length limit of 1,500 characters (slice 2.2), checked in
  `domain` like the form's 15,000-character limit and shown in `st.chat_input` as a hint. That is
  about 375 tokens, enough for a full behavioural answer of about 250 words. It raises a
  maximum-length turn above the typical 300 tokens, which the worst-case figures above include.
  Empty answers are refused, but there is no minimum, because "yes" can be a valid answer. The
  limit does not detect prompt injection (Phase 3).
- The JD and CV stay in a user message, never in the system message (ADR 0004).
- Cost per interview rises with the model: about 20 times higher on Sonnet 5.5 or Sol.
- If a later phase removes the cap, trimming has to be reconsidered.

## Amendment, 2026-12-03: cap lowered to 4

The first real interview on Luna (slice 2.4) asked 8 questions before the goodbye: 6 counted
questions plus 2 follow-ups. That felt long for a demo, and with at most one follow-up per question
the cap of 6 allows up to 12 questions.

- **Decision:** `MAX_QUESTIONS` is now 4. That still covers the 4 must-haves of the sample job
  description. Follow-ups and replies still don't count, and the 20-turn safety limit stays.
- **Progress shown:** a bar above the chat input shows "Question n of 4", so the candidate can see
  the end coming. It counts only new questions, so it stays on the same number during a follow-up.
- **Rejected:** counting follow-ups towards the cap. It would make the length exact, but each
  follow-up would use up a topic, so the interviewer would have a reason to skip them.
- The cost figures above assume 6 questions, so a typical interview now costs less.
