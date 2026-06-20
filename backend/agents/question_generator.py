"""
backend/agents/question_generator.py

Generates interview questions appropriate to the job role, current difficulty,
and category cycle.

Responsibilities (from MASTER_IMPLEMENTATION_GUIDE Section 4):
  - generate_opening_question(memory) -> str   warm-up, always easy
  - generate_question(memory, category) -> str role-specific, difficulty-aware,
                                              category-cycling, repeat-prevention

Does NOT:
  - Score answers
  - Decide whether to follow up
"""

from backend.memory.conversation_memory import ConversationMemory
from backend.utils.llm_client import LLMClient

try:
    from backend.utils.prompts import (
        opening_question_prompt,
        next_question_prompt,
        format_conversation_context,
    )
except ImportError:
    # Prompts module not yet generated — import will resolve once Step 5 is done.
    opening_question_prompt = None  # type: ignore[assignment]
    next_question_prompt = None     # type: ignore[assignment]

    def format_conversation_context(recent_messages: list) -> str:  # type: ignore[no-redef]
        return ""

try:
    from backend.config import LLM_DEFAULT_TEMPERATURE, LLM_MAX_TOKENS, CONTEXT_WINDOW
except ImportError:
    LLM_DEFAULT_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 1024
    CONTEXT_WINDOW: int = 6

# Difficulty level → descriptive label used inside prompts.
_DIFFICULTY_DESC: dict = {
    1: "easy",
    2: "intermediate",
    3: "advanced",
}


class QuestionGenerator:
    """
    Generates interview questions for the given job role.

    Uses LLMClient for generation and checks memory.asked_questions to
    prevent repeat questions across the session.

    All signatures match PROJECT_CONTRACT Section 4 exactly. generate_question
    now additionally grounds its prompt in recent conversation history (pulled
    from the `memory` object it already received per the contract), so the
    interview reads as one continuous conversation rather than a sequence of
    isolated, context-free LLM calls.
    """

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    # generate_opening_question

    def generate_opening_question(self, memory: ConversationMemory) -> str:
        """
        Generates one warm-up opening question.
        Always easy. Always first.
        Adds the question to memory.asked_questions.
        Sets memory.current_question.

        Signature matches PROJECT_CONTRACT Section 4 exactly.
        """
        messages = opening_question_prompt(memory.job_role)
        question = self._llm.chat(
            messages,
            temperature=LLM_DEFAULT_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        ).strip()

        memory.asked_questions.add(question)
        memory.current_question = question
        return question

    # generate_question

    def generate_question(self, memory: ConversationMemory, category: str) -> str:
        """
        Generates one question for the given category at the current difficulty.
        Checks memory.asked_questions to prevent repeats.
        Adds the generated question to memory.asked_questions.
        Sets memory.current_question.

        Signature matches PROJECT_CONTRACT Section 4 exactly (unchanged —
        `memory` was already passed in, so no new parameter was needed to
        give this method access to conversation history).
        """
        difficulty_desc = _DIFFICULTY_DESC.get(memory.difficulty, "intermediate")

        # Build a readable string of already-asked questions to pass into the prompt
        # so the LLM can avoid repeating them.
        already_asked = (
            "\n".join(f"- {q}" for q in memory.asked_questions)
            if memory.asked_questions
            else "None"
        )

        # Ground this question in recent conversation so the interview feels
        # continuous rather than a series of isolated, context-free prompts.
        conversation_context = format_conversation_context(
            memory.get_recent_messages(CONTEXT_WINDOW)
        )

        messages = next_question_prompt(
            job_role=memory.job_role,
            difficulty_desc=difficulty_desc,
            category=category,
            already_asked=already_asked,
            conversation_context=conversation_context,
        )

        question = self._llm.chat(
            messages,
            temperature=LLM_DEFAULT_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        ).strip()

        memory.asked_questions.add(question)
        memory.current_question = question
        return question