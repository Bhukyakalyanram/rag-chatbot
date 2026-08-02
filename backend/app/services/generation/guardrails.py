"""
Guardrails (Phase 6 / FR-11, FR-15): confidence scoring and the hard
"refuse rather than guess" rule when retrieval doesn't support an answer.
"""
from dataclasses import dataclass

# Below this relevance score, retrieved context is considered too weak to
# ground an answer in.
MIN_RELEVANCE_THRESHOLD = 0.35

# Below this confidence, flag the answer for human/manager review instead
# of auto-serving it as authoritative (FR-11, FR-14).
LOW_CONFIDENCE_THRESHOLD = 0.55


@dataclass
class GuardrailResult:
    should_answer: bool
    confidence_score: float
    needs_review: bool
    refusal_reason: str | None = None


def evaluate(chunks: list) -> GuardrailResult:
    if not chunks:
        return GuardrailResult(
            should_answer=False,
            confidence_score=0.0,
            needs_review=True,
            refusal_reason="No relevant knowledge base content was found for this question.",
        )

    top_score = chunks[0].relevance_score
    # Weight top match heavily but let supporting matches nudge confidence up.
    supporting = [c.relevance_score for c in chunks[1:3]]
    avg_supporting = sum(supporting) / len(supporting) if supporting else 0.0
    confidence = round(0.7 * top_score + 0.3 * avg_supporting, 4)

    if top_score < MIN_RELEVANCE_THRESHOLD:
        return GuardrailResult(
            should_answer=False,
            confidence_score=confidence,
            needs_review=True,
            refusal_reason="The knowledge base does not contain content closely related enough to this question to answer reliably.",
        )

    return GuardrailResult(
        should_answer=True,
        confidence_score=confidence,
        needs_review=confidence < LOW_CONFIDENCE_THRESHOLD,
    )
