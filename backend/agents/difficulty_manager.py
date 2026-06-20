"""
backend/agents/difficulty_manager.py

Reads recent scores from ConversationMemory and updates memory.difficulty.

Responsibilities (from MASTER_IMPLEMENTATION_GUIDE Section 4):
  - adjust(memory) -> int (new difficulty level 1-3)
  - Escalate if last 2 scores average >= 4.0 and difficulty < 3
  - Ease if last 2 scores average <= 2.0 and difficulty > 1
  - Called every 2 answers

Does NOT:
  - Score answers
"""

from backend.memory.conversation_memory import ConversationMemory

# Import thresholds from config; fall back to defaults if config not yet present.
try:
    from backend.config import (
        DIFFICULTY_ESCALATE_THRESHOLD,
        DIFFICULTY_EASE_THRESHOLD,
        DIFFICULTY_WINDOW,
    )
except ImportError:
    DIFFICULTY_ESCALATE_THRESHOLD: float = 4.0
    DIFFICULTY_EASE_THRESHOLD: float = 2.0
    DIFFICULTY_WINDOW: int = 2


class DifficultyManager:
    """
    Adjusts interview difficulty based on recent answer scores.

    Difficulty levels:
      1 = Easy   — introductory, conceptual, definition-level
      2 = Medium — applied, scenario-based, intermediate technical
      3 = Hard   — deep technical, architectural, under-pressure

    Adjustment logic (called every 2 answers):
      - Read last DIFFICULTY_WINDOW scores from memory.answer_records
      - avg = mean of those scores
      - if avg >= DIFFICULTY_ESCALATE_THRESHOLD and difficulty < 3: difficulty += 1
      - if avg <= DIFFICULTY_EASE_THRESHOLD and difficulty > 1:     difficulty -= 1
      - Otherwise: no change
    """

    def __init__(self) -> None:
        # No LLM client — purely algorithmic.
        pass

    # adjust

    def adjust(self, memory: ConversationMemory) -> int:
        """
        Reads last DIFFICULTY_WINDOW scores from memory.answer_records.
        Updates memory.difficulty if adjustment is warranted.
        Returns new difficulty level (1, 2, or 3).
        No-op (returns current difficulty) if fewer than DIFFICULTY_WINDOW records exist.

        Signature matches PROJECT_CONTRACT Section 4 exactly.
        """
        records = memory.answer_records

        # Guard: not enough data yet.
        if len(records) < DIFFICULTY_WINDOW:
            return memory.difficulty

        # Take the last DIFFICULTY_WINDOW scores.
        last_scores = [r.score for r in records[-DIFFICULTY_WINDOW:]]
        avg = sum(last_scores) / len(last_scores)

        current = memory.difficulty

        if avg >= DIFFICULTY_ESCALATE_THRESHOLD and current < 3:
            memory.difficulty = current + 1
        elif avg <= DIFFICULTY_EASE_THRESHOLD and current > 1:
            memory.difficulty = current - 1
        # else: no change

        return memory.difficulty