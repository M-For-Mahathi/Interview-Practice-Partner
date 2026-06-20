"""
ConversationMemory — the single source of truth for one interview session.

Lives for the lifetime of the session (in-memory only, no persistence).

AnswerRecord stores each scored question-answer pair.

This module contains no business logic, no LLM calls, and no agent logic.
It only stores and exposes interview state.
"""

from dataclasses import dataclass
from typing import Dict, List, Set


# ---------------------------------------------------------------------------
# AnswerRecord
# ---------------------------------------------------------------------------

@dataclass
class AnswerRecord:
    """
    Stores one scored question-answer pair.
    Created by ConversationMemory.add_answer_record().
    """

    question: str
    answer: str
    score: int
    category: str  # technical | behavioural | situational
    follow_up_asked: bool = False
    follow_up_answer: str = ""


# ---------------------------------------------------------------------------
# ConversationMemory
# ---------------------------------------------------------------------------

class ConversationMemory:
    """
    The single source of truth for one interview session.

    Stores all interview state but contains no decision-making,
    orchestration, or LLM calls.
    """

    def __init__(self) -> None:
        # Identity
        self.session_id: str = ""
        self.job_role: str = ""
        self.candidate_name: str = ""

        # Interview phase
        self.phase: str = "intro"  # intro | questioning | wrap_up | complete

        # Difficulty (1 = easy, 2 = medium, 3 = hard)
        self.difficulty: int = 2

        # Question tracking
        self.question_count: int = 0
        self.max_questions: int = 8

        # Conversation history
        self.messages: List[Dict] = []

        # Scored Q&A history
        self.answer_records: List[AnswerRecord] = []

        # Prevent repeated questions
        self.asked_questions: Set[str] = set()

        # Persona detection
        self.persona: str = "normal"

        # Follow-up state
        self.current_question: str = ""
        self.awaiting_follow_up: bool = False

        # Optional metadata for reporting
        self.topics_covered: List[str] = []

    # ------------------------------------------------------------------
    # Mutation helpers
    # ------------------------------------------------------------------

    def add_message(self, role: str, content: str) -> None:
        """Append one chat message to the conversation history."""
        self.messages.append({"role": role, "content": content})

    def add_answer_record(
        self,
        question: str,
        answer: str,
        score: int,
        category: str,
    ) -> None:
        """
        Store one scored answer and increment the question count.
        """
        self.answer_records.append(
            AnswerRecord(
                question=question,
                answer=answer,
                score=score,
                category=category,
            )
        )
        self.question_count += 1

    # ------------------------------------------------------------------
    # Derived metrics
    # ------------------------------------------------------------------

    def get_average_score(self) -> float:
        """
        Return the average answer score.
        Returns 3.0 if no answers have been recorded.
        """
        if not self.answer_records:
            return 3.0

        return sum(r.score for r in self.answer_records) / len(self.answer_records)

    def get_recent_messages(self, n: int = 6) -> List[Dict]:
        """
        Return the most recent n messages.
        Returns a copy to prevent accidental mutation.
        """
        return self.messages[-n:] if len(self.messages) > n else list(self.messages)

    def get_scores_by_category(self) -> Dict[str, float]:
        """
        Return average score per category.

        Example:
        {
            "technical": 4.0,
            "behavioural": 3.5,
            "situational": 5.0
        }
        """
        category_scores: Dict[str, List[int]] = {}

        for record in self.answer_records:
            category_scores.setdefault(record.category, []).append(record.score)

        return {
            category: sum(scores) / len(scores)
            for category, scores in category_scores.items()
        }

    def is_interview_complete(self) -> bool:
        """Return True once the interview reaches max_questions."""
        return self.question_count >= self.max_questions

    def summary_for_report(self) -> Dict:
        """
        Return all information required by ReportGenerator.
        """
        return {
            "job_role": self.job_role,
            "candidate_name": self.candidate_name,
            "question_count": self.question_count,
            "average_score": self.get_average_score(),
            "scores_by_category": self.get_scores_by_category(),
            "answer_records": [
                {
                    "question": record.question,
                    "answer": record.answer,
                    "score": record.score,
                    "category": record.category,
                    "follow_up_asked": record.follow_up_asked,
                    "follow_up_answer": record.follow_up_answer,
                }
                for record in self.answer_records
            ],
            "difficulty_reached": self.difficulty,
            "persona_detected": self.persona,
        }