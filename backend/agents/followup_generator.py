"""
backend/agents/followup_generator.py

Decides whether a follow-up question is warranted and generates one if so.

Responsibilities (from MASTER_IMPLEMENTATION_GUIDE Section 4 & 9):
  - should_follow_up(answer, score) -> bool
      True if score <= FOLLOW_UP_SCORE_THRESHOLD
      OR len(answer.split()) < FOLLOW_UP_WORD_THRESHOLD
  - generate_followup(memory, last_answer) -> str
      Generates a targeted follow-up using the current question as context.

Does NOT:
  - Score answers (score is passed in, not computed here)
"""

from backend.memory.conversation_memory import ConversationMemory
from backend.utils.llm_client import LLMClient

try:
    from backend.utils.prompts import followup_prompt, format_conversation_context
except ImportError:
    followup_prompt = None  # type: ignore[assignment]

    def format_conversation_context(recent_messages: list) -> str:  # type: ignore[no-redef]
        return ""

try:
    from backend.config import (
        FOLLOW_UP_SCORE_THRESHOLD,
        FOLLOW_UP_WORD_THRESHOLD,
        LLM_DEFAULT_TEMPERATURE,
        LLM_MAX_TOKENS,
        CONTEXT_WINDOW,
    )
except ImportError:
    FOLLOW_UP_SCORE_THRESHOLD: int = 2
    FOLLOW_UP_WORD_THRESHOLD: int = 25
    LLM_DEFAULT_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 1024
    CONTEXT_WINDOW: int = 6


class FollowupGenerator:
    """
    Evaluates whether a follow-up question should be generated and produces
    a targeted follow-up if so.

    Key constraint (from MASTER_IMPLEMENTATION_GUIDE Section 9):
      - Maximum ONE follow-up per question. Once follow_up_asked is set on an
        AnswerRecord, should_follow_up() will not fire again for that record.

    All signatures match PROJECT_CONTRACT Section 4 exactly. generate_followup
    now additionally grounds its prompt in recent conversation history (pulled
    from the `memory` object it already received per the contract).
    """

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    # should_follow_up

    def should_follow_up(self, answer: str, score: int) -> bool:
        """
        Returns True if:
          - score <= FOLLOW_UP_SCORE_THRESHOLD  (answer was weak or irrelevant), OR
          - len(answer.split()) < FOLLOW_UP_WORD_THRESHOLD  (answer was too brief)

        The word-count threshold is 25 (not 20 as in V1) to catch terse-but-complete
        answers (MASTER_IMPLEMENTATION_GUIDE Section 9).

        Signature matches PROJECT_CONTRACT Section 4 exactly.
        """
        if score <= FOLLOW_UP_SCORE_THRESHOLD:
            return True
        if len(answer.split()) < FOLLOW_UP_WORD_THRESHOLD:
            return True
        return False

    # generate_followup

    def generate_followup(
        self,
        memory: ConversationMemory,
        last_answer: str,
    ) -> str:
        """
        Generates one targeted follow-up question.
        Uses memory.current_question and last_answer as context.

        Also marks the most-recent AnswerRecord.follow_up_asked = True to
        prevent a second follow-up being generated for the same question
        (MASTER_IMPLEMENTATION_GUIDE Section 9).

        Signature matches PROJECT_CONTRACT Section 4 exactly (unchanged —
        `memory` was already passed in).
        """
        conversation_context = format_conversation_context(
            memory.get_recent_messages(CONTEXT_WINDOW)
        )

        messages = followup_prompt(
            job_role=memory.job_role,
            original_question=memory.current_question,
            last_answer=last_answer,
            conversation_context=conversation_context,
        )

        followup = self._llm.chat(
            messages,
            temperature=LLM_DEFAULT_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        ).strip()

        # Mark the most-recent AnswerRecord so we never follow up twice.
        if memory.answer_records:
            memory.answer_records[-1].follow_up_asked = True

        return followup