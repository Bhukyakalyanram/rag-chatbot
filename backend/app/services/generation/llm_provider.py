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
    def generate(self, question: str, chunks: list, history: list = None) -> str:
        ...


class OpenAILLMProvider(LLMProvider):
    def __init__(self):
        from openai import OpenAI
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def generate(self, question: str, chunks: list, history: list = None) -> str:
        try:
            msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
            if history:
                for h in history:
                    msgs.append({"role": "assistant" if h.sender.value == "bot" else "user", "content": h.content})
            msgs.append({"role": "user", "content": build_user_prompt(question, chunks)})

            resp = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=msgs,
                temperature=0.2,
            )
            return resp.choices[0].message.content
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(
                "OpenAI text generation failed (possibly quota exceeded). Falling back to mock generator. Error: %s",
                e
            )
            fallback = MockLLMProvider()
            extractive_ans = fallback.generate(question, chunks, history)
            return (
                "[System Note: OpenAI API Quota Exceeded / Error. Falling back to local offline extraction]\n\n"
                f"{extractive_ans}"
            )


class AnthropicLLMProvider(LLMProvider):
    def __init__(self):
        from anthropic import Anthropic
        self.client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    def generate(self, question: str, chunks: list, history: list = None) -> str:
        msgs = []
        if history:
            for h in history:
                msgs.append({"role": "assistant" if h.sender.value == "bot" else "user", "content": h.content})
        msgs.append({"role": "user", "content": build_user_prompt(question, chunks)})

        resp = self.client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=600,
            system=SYSTEM_PROMPT,
            messages=msgs,
        )
        return "".join(block.text for block in resp.content if block.type == "text")


class MockLLMProvider(LLMProvider):
    """Deterministic extractive answer: surfaces the most relevant sentences
    from the top retrieved chunks, each tagged with its [Source N] label."""

    def generate(self, question: str, chunks: list, history: list = None) -> str:
        if not chunks:
            return "I don't have information to answer that."

        lines = [f"Based on the knowledge base, here's what I found for: \"{question}\""]
        for i, chunk in enumerate(chunks, start=1):
            snippet = chunk.content.strip()
            if len(snippet) > 320:
                snippet = snippet[:320].rsplit(" ", 1)[0] + "…"
            lines.append(f"[Source {i}] {snippet}")
        return "\n\n".join(lines)


class OllamaLLMProvider(LLMProvider):
    def generate(self, question: str, chunks: list, history: list = None) -> str:
        import urllib.request
        import json
        
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
        if history:
            for h in history:
                msgs.append({"role": "assistant" if h.sender.value == "bot" else "user", "content": h.content})
        msgs.append({"role": "user", "content": build_user_prompt(question, chunks)})

        payload = {
            "model": "llama3.2",
            "messages": msgs,
            "options": {
                "temperature": 0.2,
                "num_predict": 512,
            },
            "stream": False
        }
        try:
            req = urllib.request.Request(
                f"{settings.OLLAMA_URL.rstrip('/')}/api/chat",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=120) as response:
                res = json.loads(response.read().decode())
                return res["message"]["content"]
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning("Ollama local generation failed. Error: %s", e)
            fallback = MockLLMProvider()
            ans = fallback.generate(question, chunks, history)
            return f"[Ollama Error: offline. Showing Local Fallback]\n\n{ans}"


def get_llm_provider() -> LLMProvider:
    if settings.LLM_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        return OpenAILLMProvider()
    elif settings.LLM_PROVIDER == "anthropic" and settings.ANTHROPIC_API_KEY:
        return AnthropicLLMProvider()
    elif settings.LLM_PROVIDER == "ollama":
        return OllamaLLMProvider()
    else:
        return MockLLMProvider()
