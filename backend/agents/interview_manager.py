"""
InterviewManager — Central orchestrator for the Interview Practice Partner.
All API calls route through this class. It owns the session registry and
coordinates all agent calls in the correct order per turn.
"""

import re

from backend.memory.conversation_memory import ConversationMemory, AnswerRecord
from backend.agents.question_generator import QuestionGenerator
from backend.agents.followup_generator import FollowupGenerator
from backend.agents.answer_evaluator import AnswerEvaluator
from backend.agents.difficulty_manager import DifficultyManager
from backend.agents.persona_detector import PersonaDetector
from backend.agents.report_generator import ReportGenerator
from backend.utils.llm_client import LLMClient
from backend.utils import prompts
from backend.config import CATEGORY_CYCLE, MAX_QUESTIONS, CONTEXT_WINDOW


def _message_matches_signal(normalised: str, signal: str) -> bool:
    """
    Returns True if `signal` appears in `normalised` as a whole word/phrase.

    A naive `signal in normalised` substring check is unsafe for short
    readiness signals like "go" or "ok" — they are substrings of ordinary
    words such as "going", "good", "broke", "ago" — which would otherwise
    cause the intro phase to transition prematurely on unrelated input.
    """
    pattern = r"\b" + re.escape(signal) + r"\b"
    return re.search(pattern, normalised) is not None


class InterviewManager:
    """
    Single entry point for all business logic.
    Owns the in-memory session registry (dict[str, ConversationMemory]).
    Every API call from main.py calls exactly one method here.
    """

    def __init__(self) -> None:
        self.sessions: dict[str, ConversationMemory] = {}

        # Shared LLM client injected into agents
        self._llm = LLMClient()

        # Agent instances
        self._question_generator = QuestionGenerator(self._llm)
        self._followup_generator = FollowupGenerator(self._llm)
        self._answer_evaluator = AnswerEvaluator(self._llm)
        self._difficulty_manager = DifficultyManager()
        self._persona_detector = PersonaDetector()
        self._report_generator = ReportGenerator(self._llm)

    # Public API

    def create_session(
        self,
        session_id: str,
        job_role: str,
        candidate_name: str,
    ) -> str:
        """
        Creates and stores a ConversationMemory for the given session_id.
        Returns the opening greeting string.
        """
        memory = ConversationMemory()
        memory.session_id = session_id
        memory.job_role = job_role
        memory.candidate_name = candidate_name
        memory.phase = "intro"
        memory.max_questions = MAX_QUESTIONS

        self.sessions[session_id] = memory

        greeting = (
            f"Hi {candidate_name}! 👋 Welcome to your mock interview for the "
            f"**{job_role}** role.\n\n"
            f"Here's what to expect:\n"
            f"- **{MAX_QUESTIONS} questions** covering technical, behavioural, and situational topics\n"
            f"- Adaptive difficulty — questions get harder or easier based on your answers\n"
            f"- Follow-up questions if an answer needs more depth\n\n"
            f"Take your time, answer as you would in a real interview, and feel free to ask "
            f"for clarification before we begin.\n\n"
            f"**Are you ready to start?** (Type 'yes', 'ready', or 'start' when you are!)"
        )

        memory.add_message("assistant", greeting)
        return greeting

    def process_message(
        self,
        session_id: str,
        user_message: str,
    ) -> dict:
        """
        Main routing function. Called by the /chat endpoint.
        Returns a dict matching ChatResponse fields.
        """
        memory = self.sessions.get(session_id)
        if memory is None:
            return {
                "session_id": session_id,
                "reply": "Session not found. Please start a new interview.",
                "phase": "error",
                "question_count": 0,
                "max_questions": MAX_QUESTIONS,
                "difficulty": 2,
                "is_complete": False,
            }

        # Step 1: Append user message to memory
        memory.add_message("user", user_message)

        # Step 2: Persona detection (always runs first)
        self._persona_detector.detect(user_message, memory)

        # Step 3: Off-topic check (only during questioning phase)
        if memory.phase == "questioning" and self._persona_detector.is_off_topic(user_message):
            redirect = self._persona_detector.get_redirect_response()
            memory.add_message("assistant", redirect)
            return self._build_response(memory, redirect)

        # Step 4: Route by phase
        try:
            if memory.phase == "intro":
                reply = self._handle_intro(memory, user_message)
            elif memory.phase == "questioning":
                reply = self._handle_questioning(memory, user_message)
            elif memory.phase == "wrap_up":
                reply = self._handle_wrap_up(memory)
            elif memory.phase == "complete":
                reply = (
                    "Your interview is complete! 🎉 Click **Generate Report** above "
                    "to receive your personalised feedback."
                )
            else:
                reply = "Something unexpected happened. Please start a new interview."
        except Exception as exc:  # noqa: BLE001
            reply = (
                f"I encountered an issue processing your message. "
                f"Please try again. (Error: {exc})"
            )

        # Step 5: Append agent reply to memory
        memory.add_message("assistant", reply)

        return self._build_response(memory, reply)

    def get_report(self, session_id: str) -> dict:
        """
        Called by the /report endpoint.
        Returns dict with 'report' (str) and 'scores' (dict).
        """
        memory = self.sessions.get(session_id)
        if memory is None:
            return {
                "report": "Session not found. Cannot generate report.",
                "scores": {},
            }

        report_text = self._report_generator.generate_report(memory)
        scores = memory.summary_for_report()

        return {
            "report": report_text,
            "scores": scores,
        }

    # Private phase handlers

    def _handle_intro(
        self,
        memory: ConversationMemory,
        message: str,
    ) -> str:
        """Handles the intro phase — waits for readiness signal."""
        readiness_signals = {
            "yes", "ready", "ok", "start", "begin",
            "yep", "sure", "let's go", "lets go",
            "yeah", "yup", "absolutely", "go", "go ahead",
        }
        normalised = message.strip().lower().rstrip("!.,")

        if normalised in readiness_signals or any(
            _message_matches_signal(normalised, sig) for sig in readiness_signals
        ):
            # Transition to questioning
            memory.phase = "questioning"
            opening_question = self._question_generator.generate_opening_question(memory)
            memory.current_question = opening_question
            return (
                f"Great! Let's get started. 🚀\n\n"
                f"**Question 1:** {opening_question}"
            )

        # Not ready — answer any pre-interview question and prompt to begin
        pre_interview_messages = prompts.pre_interview_prompt(
            candidate_name=memory.candidate_name,
            job_role=memory.job_role,
            user_message=message,
        )
        response = self._llm.chat(pre_interview_messages, temperature=0.7)
        return response + "\n\nWhenever you're ready, just say **'start'** or **'ready'**!"

    def _handle_questioning(
        self,
        memory: ConversationMemory,
        answer: str,
    ) -> str:
        """Handles the questioning phase — scoring, follow-ups, difficulty, next question."""

        # Handle follow-up answer
        if memory.awaiting_follow_up:
            # Store follow-up answer in the last AnswerRecord
            if memory.answer_records:
                last_record = memory.answer_records[-1]
                last_record.follow_up_answer = answer

                # Re-evaluate combined answer, grounded in recent conversation
                combined = f"{last_record.answer} [Follow-up:] {answer}"
                conversation_context = prompts.format_conversation_context(
                    memory.get_recent_messages(CONTEXT_WINDOW)
                )
                new_score = self._answer_evaluator.evaluate(
                    last_record.question,
                    combined,
                    memory.job_role,
                    conversation_context=conversation_context,
                )
                last_record.score = new_score

            memory.awaiting_follow_up = False
            # Fall through to difficulty check + next question generation below

        else:
            # Evaluate the current answer, grounded in recent conversation
            conversation_context = prompts.format_conversation_context(
                memory.get_recent_messages(CONTEXT_WINDOW)
            )
            score = self._answer_evaluator.evaluate(
                memory.current_question,
                answer,
                memory.job_role,
                conversation_context=conversation_context,
            )

            # Determine category from cycle
            category = CATEGORY_CYCLE[memory.question_count % len(CATEGORY_CYCLE)]

            # Store the answer record (also increments question_count)
            memory.add_answer_record(
                question=memory.current_question,
                answer=answer,
                score=score,
                category=category,
            )

            # Follow-up check
            if self._followup_generator.should_follow_up(answer, score):
                followup_q = self._followup_generator.generate_followup(memory, answer)
                memory.awaiting_follow_up = True
                # Mark the last record as having received a follow-up
                if memory.answer_records:
                    memory.answer_records[-1].follow_up_asked = True
                memory.current_question = followup_q
                return followup_q
            # Fall through to difficulty check + next question generation below

        # Difficulty adjustment (every 2 answers) — runs whether this turn was
        # a fresh answer or the resolution of a follow-up.
        if memory.question_count % 2 == 0:
            self._difficulty_manager.adjust(memory)

        # Check if interview is complete
        if memory.is_interview_complete():
            memory.phase = "wrap_up"
            return self._handle_wrap_up(memory)

        # Generate next question
        category = CATEGORY_CYCLE[memory.question_count % len(CATEGORY_CYCLE)]
        next_question = self._question_generator.generate_question(memory, category)
        memory.current_question = next_question

        question_number = memory.question_count + 1

        # Build acknowledgement + next question using persona tone
        tone_instruction = self._persona_detector.get_tone_instruction(memory.persona)
        ack_messages = prompts.acknowledgement_prompt(
            tone_instruction=tone_instruction,
            last_answer=answer,
        )
        acknowledgement = self._llm.chat(ack_messages, temperature=0.7)

        return f"{acknowledgement}\n\n**Question {question_number}:** {next_question}"

    def _handle_wrap_up(self, memory: ConversationMemory) -> str:
        """Returns closing message and immediately transitions to complete."""
        memory.phase = "complete"
        return (
            f"That's a wrap, {memory.candidate_name}! 🎉\n\n"
            f"You've completed all {memory.max_questions} questions for the "
            f"**{memory.job_role}** role. "
            f"Thank you for your time and thoughtful answers.\n\n"
            f"Click the **Generate Report** button to receive your personalised "
            f"feedback, scores, and hiring recommendation."
        )

    def _build_response(self, memory: ConversationMemory, reply: str) -> dict:
        """Builds the standard ChatResponse dict from current memory state."""
        return {
            "session_id": memory.session_id,
            "reply": reply,
            "phase": memory.phase,
            "question_count": memory.question_count,
            "max_questions": memory.max_questions,
            "difficulty": memory.difficulty,
            "is_complete": memory.phase == "complete",
        }