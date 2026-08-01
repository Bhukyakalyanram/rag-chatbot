"""
Pluggable embedding providers.

- OpenAIEmbeddingProvider: real embeddings via OpenAI's API (used in production
  once OPENAI_API_KEY is set).
- LocalHashEmbeddingProvider: a dependency-free, deterministic fallback that
  needs no external API or model download. It lets the full ingestion +
  retrieval + generation pipeline run and be verified end-to-end offline
  (e.g. in CI, or before API keys are provisioned). It is NOT semantically
  strong — swap EMBEDDING_PROVIDER=openai in .env for real semantic search.
"""
import hashlib
import math
import re
from abc import ABC, abstractmethod

from app.core.config import settings

_TOKEN_RE = re.compile(r"[a-z0-9]+")
LOCAL_EMBEDDING_DIM = 384


class EmbeddingProvider(ABC):
    dimension: int

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        ...


class OpenAIEmbeddingProvider(EmbeddingProvider):
    dimension = 1536  # text-embedding-3-small

    def __init__(self):
        from openai import OpenAI
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self.client.embeddings.create(model="text-embedding-3-small", input=texts)
        return [d.embedding for d in resp.data]


class LocalHashEmbeddingProvider(EmbeddingProvider):
    """
    Deterministic bag-of-words feature-hashing embedding. Same word -> same
    bucket every run, so cosine similarity rewards shared vocabulary between
    a query and a chunk. Good enough to prove the retrieval/generation
    pipeline end-to-end without any external API dependency.
    """
    dimension = LOCAL_EMBEDDING_DIM

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dimension
        tokens = _TOKEN_RE.findall(text.lower())
        for tok in tokens:
            h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
            idx = h % self.dimension
            sign = 1.0 if (h // self.dimension) % 2 == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


_provider_instance: EmbeddingProvider | None = None


def get_embedding_provider() -> EmbeddingProvider:
    global _provider_instance
    if _provider_instance is not None:
        return _provider_instance

    if settings.LLM_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        _provider_instance = OpenAIEmbeddingProvider()
    else:
        _provider_instance = LocalHashEmbeddingProvider()
    return _provider_instance
