"""
Pluggable embedding providers.

Priority order (controlled by EMBEDDING_PROVIDER in .env):
  - cohere   → CohereEmbeddingProvider  (embed-english-v3.0, 1024-dim, free tier)
  - openai   → OpenAIEmbeddingProvider  (text-embedding-3-small, 1536-dim)
  - ollama   → OllamaEmbeddingProvider  (nomic-embed-text, 768-dim, local)
  - <other>  → LocalHashEmbeddingProvider (384-dim, deterministic, offline fallback)

IMPORTANT: Switching providers invalidates all existing ChromaDB vectors because
the embedding dimensions differ. Delete the chroma persist directory and re-ingest
all documents after changing EMBEDDING_PROVIDER.
"""
import hashlib
import logging
import math
import re
from abc import ABC, abstractmethod

from app.core.config import settings

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9]+")
LOCAL_EMBEDDING_DIM = 384


class EmbeddingProvider(ABC):
    dimension: int

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        ...


# ---------------------------------------------------------------------------
# Cohere — free tier supports embed-english-v3.0 (1024-dim)
# ---------------------------------------------------------------------------

class CohereEmbeddingProvider(EmbeddingProvider):
    """
    Uses Cohere's embed-english-v3.0 model (1024-dimensional).
    Batches requests to stay within the API's 96-text-per-call limit.
    input_type is set per call:
      - "search_document"  → ingestion
      - "search_query"     → retrieval query
    """
    dimension = 1024
    _MAX_BATCH = 96  # Cohere's per-request limit

    def __init__(self):
        import cohere
        self._client = cohere.ClientV2(api_key=settings.COHERE_API_KEY)

    def embed(
        self,
        texts: list[str],
        input_type: str = "search_document",
    ) -> list[list[float]]:
        """Embed a list of texts. Set input_type='search_query' for queries."""
        if not texts:
            return []

        all_embeddings: list[list[float]] = []
        for i in range(0, len(texts), self._MAX_BATCH):
            batch = texts[i : i + self._MAX_BATCH]
            try:
                response = self._client.embed(
                    texts=batch,
                    model="embed-english-v3.0",
                    input_type=input_type,
                    embedding_types=["float"],
                )
                all_embeddings.extend(response.embeddings.float)
            except Exception as exc:
                logger.error(
                    "Cohere embedding batch %d failed, falling back to local hash: %s",
                    i // self._MAX_BATCH,
                    exc,
                )
                fallback = LocalHashEmbeddingProvider()
                fallback.dimension = self.dimension
                all_embeddings.extend(fallback.embed(batch))

        return all_embeddings


# ---------------------------------------------------------------------------
# OpenAI — text-embedding-3-small (1536-dim)
# ---------------------------------------------------------------------------

class OpenAIEmbeddingProvider(EmbeddingProvider):
    dimension = 1536  # text-embedding-3-small

    def __init__(self):
        from openai import OpenAI
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            resp = self.client.embeddings.create(
                model="text-embedding-3-small", input=texts
            )
            return [d.embedding for d in resp.data]
        except Exception as e:
            logger.warning(
                "OpenAI embedding API failed. Falling back to local hash. Error: %s", e
            )
            fallback = LocalHashEmbeddingProvider()
            fallback.dimension = self.dimension
            return fallback.embed(texts)


# ---------------------------------------------------------------------------
# Ollama — nomic-embed-text (768-dim, local)
# ---------------------------------------------------------------------------

class OllamaEmbeddingProvider(EmbeddingProvider):
    dimension = 768

    def embed(self, texts: list[str]) -> list[list[float]]:
        import json
        import urllib.request

        embeddings: list[list[float]] = []
        batch_size = 32

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            try:
                payload = {"model": "nomic-embed-text", "input": batch}
                req = urllib.request.Request(
                    f"{settings.OLLAMA_URL.rstrip('/')}/api/embed",
                    data=json.dumps(payload).encode(),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(
                    req, timeout=settings.OLLAMA_EMBEDDING_TIMEOUT_SECONDS
                ) as response:
                    res = json.loads(response.read().decode())
                    batch_embs = res.get("embeddings", [])
                    if not batch_embs:
                        raise ValueError("No embeddings returned")
                    embeddings.extend(batch_embs)
            except Exception as exc:
                logger.error("Ollama batch %d failed: %s", i // batch_size, exc)
                fallback = LocalHashEmbeddingProvider()
                fallback.dimension = self.dimension
                embeddings.extend(fallback.embed(batch))

        return embeddings


# ---------------------------------------------------------------------------
# Local / Offline — deterministic bag-of-words feature hashing (384-dim)
# ---------------------------------------------------------------------------

class LocalHashEmbeddingProvider(EmbeddingProvider):
    """
    Deterministic bag-of-words feature-hashing embedding.
    No external dependencies. Semantically weak — use only as a last resort.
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


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def get_embedding_provider() -> EmbeddingProvider:
    provider = settings.EMBEDDING_PROVIDER.lower()

    if provider == "cohere" and settings.COHERE_API_KEY:
        return CohereEmbeddingProvider()

    if provider == "openai" and settings.OPENAI_API_KEY:
        return OpenAIEmbeddingProvider()

    if provider == "ollama":
        return OllamaEmbeddingProvider()

    logger.warning(
        "EMBEDDING_PROVIDER=%r but no matching API key found. "
        "Falling back to LocalHashEmbeddingProvider (weak semantics).",
        settings.EMBEDDING_PROVIDER,
    )
    return LocalHashEmbeddingProvider()
