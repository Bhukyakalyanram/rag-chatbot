"""Prompt templates for grounded, cited RAG answers (Phase 6)."""

SYSTEM_PROMPT = """You are a knowledge base assistant. Answer the user's question using ONLY the
provided context passages below. Follow these rules strictly:

1. Only use information found in the context. Do not use outside knowledge.
2. If the context does not contain enough information to answer, say so plainly
   instead of guessing.
3. Cite which passage(s) you used by their [Source N] label inline in your answer.
4. Be concise and direct.
"""


def build_context_block(chunks) -> str:
    """chunks: list of RetrievedChunk"""
    parts = []
    for i, c in enumerate(chunks, start=1):
        parts.append(f"[Source {i}] (from \"{c.document_title}\")\n{c.content}")
    return "\n\n".join(parts)


def build_user_prompt(question: str, chunks) -> str:
    context = build_context_block(chunks)
    return (
        f"Context passages:\n{context}\n\n"
        f"Question: {question}\n\n"
        f"Answer using only the context above, citing [Source N] for each claim."
    )
