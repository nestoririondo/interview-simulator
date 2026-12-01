# 0003. OpenRouter through the openai SDK and Chat Completions

**Status:** accepted, 2026-12-01

## Context

The course requires OpenRouter, which exposes an OpenAI-compatible API. We need streaming, structured
outputs and token usage. I must be able to explain message roles in the review.

## Options

- **Client:** raw `httpx`, the `openai` SDK with OpenRouter's `base_url`, or LangChain.
- **Endpoint:** Chat Completions (`messages` list), or the Responses API (`input` and
  `instructions`), which is aimed more at agents and tools.

## Decision

The `openai` SDK with Chat Completions. Slice 0.5 makes one raw `httpx` call first, to show the real
request and response.

## Consequences

- Typed responses, streaming and error classes come with the SDK.
- System, user and assistant roles stay visible in one list.
- The API is stateless in this style: we send the message history every turn (strategy in Phase 2).
- OpenRouter-only fields need `extra_body`, which the SDK doesn't type.
- LangChain would hide the details this sprint is about, and comes in Sprint 2.
- If we later need agent features, the Responses API is worth another look.
