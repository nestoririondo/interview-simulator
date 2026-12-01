"""Send the same request as raw_call.py, but through our client."""

from openai.types.chat import ChatCompletionMessageParam

from interview_sim.config import load_settings
from interview_sim.llm.client import create_client, send_messages

MESSAGES: list[ChatCompletionMessageParam] = [
    {"role": "system", "content": "You are a friendly job interviewer. Be brief."},
    {"role": "user", "content": "Ask me one question for a React team lead role."},
]


def main() -> None:
    client = create_client(load_settings())
    reply = send_messages(
        client, MESSAGES, model="openai/gpt-6-luna", max_tokens=1000, reasoning_effort="low"
    )
    print(reply.text)
    print(f"\nfinish_reason: {reply.finish_reason}")
    print(f"tokens: {reply.prompt_tokens} in, {reply.completion_tokens} out")
    print(f"cost: {reply.cost} USD")


if __name__ == "__main__":
    main()
