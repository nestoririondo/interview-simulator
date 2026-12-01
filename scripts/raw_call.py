"""Send one raw request to OpenRouter and print what goes out and what comes back."""

import argparse
import json
from typing import Any

import httpx

from interview_sim.config import load_settings

URL = "https://openrouter.ai/api/v1/chat/completions"


def build_payload(temperature: float | None, strict: bool) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": "openai/gpt-6-luna",
        "messages": [
            {"role": "system", "content": "You are a friendly job interviewer. Be brief."},
            {"role": "user", "content": "Ask me one question for a React team lead role."},
        ],
        "max_tokens": 1000,
        "reasoning": {"effort": "low"},
    }
    if temperature is not None:
        payload["temperature"] = temperature
    if strict:
        # Only use providers that support every setting we send.
        payload["provider"] = {"require_parameters": True}
    return payload


def print_json(title: str, data: object) -> None:
    print(f"\n=== {title} ===")
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--temperature", type=float, default=None)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    settings = load_settings()
    payload = build_payload(args.temperature, args.strict)
    print_json("REQUEST HEADERS", {"Authorization": "Bearer ***"})
    print_json("REQUEST BODY", payload)

    headers = {"Authorization": f"Bearer {settings.openrouter_api_key}"}
    with httpx.Client(timeout=60) as client:
        response = client.post(URL, headers=headers, json=payload)

    print(f"\n=== RESPONSE: HTTP {response.status_code} ===")
    if response.is_success:
        print(json.dumps(response.json(), indent=2, ensure_ascii=False))
    else:
        print(response.text)


if __name__ == "__main__":
    main()
