"""OpenRouter judge adapter for DeepEval (ADR 0010)."""

import asyncio

from deepeval.models import DeepEvalBaseLLM
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

from interview_sim.config import load_settings
from interview_sim.llm.client import create_client, send_messages
from interview_sim.llm.costs import CallCost

JUDGE_MODEL = "anthropic/claude-sonnet-5.5"
JUDGE_MAX_TOKENS = 2000
JUDGE_REASONING_EFFORT = "low"


class OpenRouterJudge(DeepEvalBaseLLM):
    """Lets DeepEval score outputs with an OpenRouter model (ADR 0010)."""

    def __init__(
        self,
        model: str = JUDGE_MODEL,
        *,
        client: OpenAI | None = None,
        max_tokens: int = JUDGE_MAX_TOKENS,
        reasoning_effort: str = JUDGE_REASONING_EFFORT,
    ) -> None:
        # Set before super().__init__, because DeepEvalBaseLLM.__init__ calls self.load_model().
        self._client = client
        self.max_tokens = max_tokens
        self.reasoning_effort = reasoning_effort
        self.costs: list[CallCost] = []
        super().__init__(model=model)

    def load_model(self) -> OpenAI:
        if self._client is None:
            self._client = create_client(load_settings())
        return self._client

    def generate(self, prompt: str) -> str:
        messages: list[ChatCompletionMessageParam] = [{"role": "user", "content": prompt}]
        reply = send_messages(
            self.load_model(),
            messages,
            model=self.get_model_name(),
            max_tokens=self.max_tokens,
            reasoning_effort=self.reasoning_effort,
        )
        self.costs.append(CallCost.from_reply("Eval judge", self.get_model_name(), reply))
        return reply.text

    async def a_generate(self, prompt: str) -> str:
        # Run the sync OpenAI SDK call off the event loop so DeepEval's async runner stays smooth.
        return await asyncio.to_thread(self.generate, prompt)

    def get_model_name(self) -> str:
        return str(self.name)
