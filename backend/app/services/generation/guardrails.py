"""
Guardrails (FR-11, FR-15): confidence scoring and the hard
"refuse rather than guess" rule when retrieval doesn't support an answer.
"""
from dataclasses import dataclass

# Below this relevance score the top chunk is too weak to ground an answer.
# Lowered from 0.35 → 0.25 to account for Cohere's asymmetric encoding and
# the fact that small knowledge bases may produce moderate cosine similarities
# even for a correct match.
MIN_RELEVANCE_THRESHOLD = 0.25

# Below this overall confidence the answer is served but flagged for
# human / manager review (FR-11, FR-14).
LOW_CONFIDENCE_THRESHOLD = 0.50


@dataclass
class GuardrailResult:
    should_answer: bool
    confidence_score: float
    needs_review: bool
    refusal_reason: str | None = None


def evaluate(chunks: list) -> GuardrailResult:
    """
    Evaluate whether the retrieved chunks provide sufficient grounding.

    Returns:
        GuardrailResult with:
          - should_answer=False → orchestrator sends the refusal_reason to the user.
          - should_answer=True  → orchestrator proceeds to LLM generation.
    """
    # No chunks at all — nothing to answer from.
    if not chunks:
        return GuardrailResult(
            should_answer=False,
            confidence_score=0.0,
            needs_review=True,
            refusal_reason=(
                "I couldn't find any relevant content in the knowledge base for your question. "
                "Please make sure the relevant document has been uploaded and processed, "
                "or rephrase your question."
            ),
        )

    top_score = chunks[0].relevance_score

    # Weight the top match heavily; let supporting chunks nudge confidence up.
    supporting = [c.relevance_score for c in chunks[1:3]]
    avg_supporting = sum(supporting) / len(supporting) if supporting else 0.0
    confidence = round(0.7 * top_score + 0.3 * avg_supporting, 4)

    # Top chunk relevance is below the minimum threshold.
    if top_score < MIN_RELEVANCE_THRESHOLD:
        return GuardrailResult(
            should_answer=False,
            confidence_score=confidence,
            needs_review=True,
            refusal_reason=(
                "The knowledge base does not contain content closely related enough "
                "to your question to answer reliably. Try rephrasing, or ensure the "
                "relevant document has been uploaded."
            ),
        )

    return GuardrailResult(
        should_answer=True,
        confidence_score=confidence,
        needs_review=confidence < LOW_CONFIDENCE_THRESHOLD,
    )
