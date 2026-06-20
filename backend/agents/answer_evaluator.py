"""
backend/agents/answer_evaluator.py

Scores one answer against one question on a 1–5 scale using the LLM.

Responsibilities (from MASTER_IMPLEMENTATION_GUIDE Section 4):
  - evaluate(question, answer, job_role) -> int (1–5)
  - Low-temperature LLM call (0.1) with strict output constraint (single digit)
  - Safe integer parsing with fallback to 3

Does NOT:
  - Adjust difficulty
  - Generate follow-ups
"""

from backend.utils.llm_client import LLMClient

try:
    from backend.utils.prompts import scoring_prompt
except ImportError:
    scoring_prompt = None  # type: ignore[assignment]

try:
    from backend.config import LLM_SCORING_TEMPERATURE, LLM_MAX_TOKENS
except ImportError:
    LLM_SCORING_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 1024

# Scoring is a single digit — we only need a very short response.
_SCORING_MAX_TOKENS = 10


class AnswerEvaluator:
    """
    Evaluates a candidate's answer to an interview question.

    Returns an integer score from 1 (poor) to 5 (excellent).
    Uses a low-temperature LLM call (0.1) and safe-parses the output.
    Falls back to score 3 on any parse failure.

    All signatures match PROJECT_CONTRACT Section 4 exactly, with one
    additive, default-valued extension: an optional `conversation_context`
    parameter so callers (InterviewManager) can ground the scoring call in
    recent conversation history. Omitting it preserves the original
    contracted behaviour exactly.
    """

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    # evaluate

    def evaluate(
        self,
        question: str,
        answer: str,
        job_role: str,
        conversation_context: str = "",
    ) -> int:
        """
        Returns int in range 1–5.
        Uses low-temperature LLM call (temperature=LLM_SCORING_TEMPERATURE).
        Safe-parses output; returns 3 on parse failure.

        `conversation_context` is optional and defaults to "" — when omitted,
        behaviour is identical to the original contracted signature.

        Signature matches PROJECT_CONTRACT Section 4, extended additively.
        """
        messages = scoring_prompt(
            job_role=job_role,
            question=question,
            answer=answer,
            conversation_context=conversation_context,
        )

        raw = self._llm.chat(
            messages,
            temperature=LLM_SCORING_TEMPERATURE,
            max_tokens=_SCORING_MAX_TOKENS,
        ).strip()

        return self._parse_score(raw)

    # _parse_score  (private helper)

    def _parse_score(self, raw: str) -> int:
        """
        Extracts the first digit (1–5) found in the LLM response.
        Returns 3 as a safe default on any failure.
        """
        for char in raw:
            if char.isdigit():
                value = int(char)
                if 1 <= value <= 5:
                    return value

        # If we reach here the LLM returned something unexpected.
        return 3