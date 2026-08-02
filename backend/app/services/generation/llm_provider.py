"""
Pluggable LLM providers for the generation layer.

- OpenAILLMProvider / AnthropicLLMProvider: real generation once an API key
  is configured (LLM_PROVIDER=openai|anthropic in .env).
- MockLLMProvider: a dependency-free, deterministic extractive fallback.
  It builds a grounded answer directly from the retrieved passages (no
  external API call), so the full RAG pipeline can be run and verified
  offline before LLM API keys are provisioned. Swap the provider in .env
  for real generative answers — the rest of the pipeline (retrieval,
  guardrails, citations, storage) is identical either way.
"""
from abc import ABC, abstractmethod

from app.core.config import settings
from app.services.generation.prompts import SYSTEM_PROMPT, build_user_prompt


class LLMProvider(ABC):
    @abstractmethod
    def generate(self, question: str, chunks: list) -> str:
        ...


class OpenAILLMProvider(LLMProvider):
    def __init__(self):
        from openai import OpenAI
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def generate(self, question: str, chunks: list) -> str:
        resp = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(question, chunks)},
            ],
            temperature=0.2,
        )
        return resp.choices[0].message.content


class AnthropicLLMProvider(LLMProvider):
    def __init__(self):
        from anthropic import Anthropic
        self.client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    def generate(self, question: str, chunks: list) -> str:
        resp = self.client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=600,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": build_user_prompt(question, chunks)}],
        )
        return "".join(block.text for block in resp.content if block.type == "text")


class MockLLMProvider(LLMProvider):
    """Deterministic extractive answer: surfaces the most relevant sentences
    from the top retrieved chunks, each tagged with its [Source N] label."""

    def generate(self, question: str, chunks: list) -> str:
        if not chunks:
            return "I don't have information to answer that."

        lines = [f"Based on the knowledge base, here's what I found for: \"{question}\""]
        for i, chunk in enumerate(chunks, start=1):
            snippet = chunk.content.strip()
            if len(snippet) > 320:
                snippet = snippet[:320].rsplit(" ", 1)[0] + "…"
            lines.append(f"[Source {i}] {snippet}")
        return "\n\n".join(lines)


_provider_instance: LLMProvider | None = None


def get_llm_provider() -> LLMProvider:
    global _provider_instance
    if _provider_instance is not None:
        return _provider_instance

    if settings.LLM_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        _provider_instance = OpenAILLMProvider()
    elif settings.LLM_PROVIDER == "anthropic" and settings.ANTHROPIC_API_KEY:
        _provider_instance = AnthropicLLMProvider()
    else:
        _provider_instance = MockLLMProvider()
    return _provider_instance
