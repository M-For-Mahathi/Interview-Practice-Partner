"""
Typed data models for the Interview Practice Partner backend.

Contains:
- SessionState, InterviewSession: plain dataclasses used internally.
- StartInterviewRequest/Response, ChatRequest/Response, ReportResponse,
  ErrorResponse: Pydantic models used as FastAPI request/response bodies.

NOTE: AnswerRecord and ConversationMemory are defined in
backend/memory/conversation_memory.py per the project contract, not here.
InterviewSession references ConversationMemory only under TYPE_CHECKING so
this module can be imported before that file exists; the string-quoted
annotation below is never evaluated at runtime by a plain @dataclass.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

if TYPE_CHECKING:
    from backend.memory.conversation_memory import ConversationMemory


@dataclass
class SessionState:
    """A lightweight, serialisable snapshot of session metadata."""

    session_id: str
    phase: str
    question_count: int
    max_questions: int
    difficulty: int
    is_complete: bool


@dataclass
class InterviewSession:
    """The in-memory session registry entry."""

    session_id: str
    memory: "ConversationMemory"
    created_at: datetime = field(
    default_factory=lambda: datetime.now(timezone.utc)
)


class StartInterviewRequest(BaseModel):
    job_role: str
    candidate_name: str = "Candidate"


class StartInterviewResponse(BaseModel):
    session_id: str
    greeting: str
    phase: str


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    phase: str
    question_count: int
    max_questions: int
    difficulty: int
    is_complete: bool


class ReportResponse(BaseModel):
    session_id: str
    report: str
    scores: dict[str, Any]  # FIX: was dict[str, float] — scores contains strings, nested dicts, and lists, not only floats


class ErrorResponse(BaseModel):
    error: str
    detail: str