"""Prompt templates for grounded, cited RAG answers."""

SYSTEM_PROMPT = """You are a precise and helpful knowledge-base assistant.
You are given a set of numbered context passages retrieved from the knowledge base.

RULES — follow these strictly:
1. Base your answer ONLY on the context passages provided. Do not use outside knowledge.
2. For EVERY factual claim or sentence in your answer, cite the source passage using its [Source N] label inline — for example: "The refund period is 30 days [Source 2]."
3. If multiple passages support a claim, cite all of them — e.g., [Source 1][Source 3].
4. If the context passages do not contain enough information to answer the question, reply exactly: "The provided documents do not contain enough information to answer this question."
5. Never fabricate facts, names, numbers, or policies that are not explicitly stated in the context.
6. Be concise, professional, and structured. Use bullet points or numbered lists when the answer contains multiple items.
"""


def build_context_block(chunks) -> str:
    """Build a numbered context block from retrieved chunks."""
    parts = []
    for i, c in enumerate(chunks, start=1):
        parts.append(
            f"[Source {i}] — Document: \"{c.document_title}\"\n{c.content.strip()}"
        )
    return "\n\n---\n\n".join(parts)


def build_user_prompt(question: str, chunks) -> str:
    context = build_context_block(chunks)
    return (
        f"Context passages from the knowledge base:\n\n"
        f"{context}\n\n"
        f"---\n\n"
        f"Question: {question}\n\n"
        f"Answer (cite [Source N] for every claim, use only the context above):"
    )
