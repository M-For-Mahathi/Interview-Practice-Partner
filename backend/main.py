"""
backend/main.py
FastAPI application for the Interview Practice Partner.
Defines all three endpoints: GET /, POST /start, POST /chat, GET /report/{session_id}
"""

import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.agents.interview_manager import InterviewManager
from backend.models.schemas import (
    ChatRequest,
    ChatResponse,
    ErrorResponse,
    ReportResponse,
    StartInterviewRequest,
    StartInterviewResponse,
)

app = FastAPI(
    title="Interview Practice Partner API",
    version="2.0.0",
    description="AI-powered mock interview agent with adaptive difficulty and persona detection.",
)

# Allow Streamlit frontend to call the API without CORS issues
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Single shared InterviewManager instance (in-memory session registry lives here)
manager = InterviewManager()


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/")
def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "Interview Practice Partner API is running"}


# ---------------------------------------------------------------------------
# Start a new interview session
# ---------------------------------------------------------------------------

@app.post("/start", response_model=StartInterviewResponse)
def start_interview(request: StartInterviewRequest) -> StartInterviewResponse:
    """
    Create a new interview session.
    Generates a UUID session_id, creates ConversationMemory, returns greeting.
    """
    session_id = str(uuid.uuid4())

    try:
        greeting = manager.create_session(
            session_id=session_id,
            job_role=request.job_role,
            candidate_name=request.candidate_name,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Failed to create session: {exc}") from exc

    return StartInterviewResponse(
        session_id=session_id,
        greeting=greeting,
        phase="intro",
    )


# ---------------------------------------------------------------------------
# Send a chat message
# ---------------------------------------------------------------------------

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """
    Send a user message and receive the agent's reply.
    All orchestration happens inside InterviewManager.process_message().
    """
    result = manager.process_message(
        session_id=request.session_id,
        user_message=request.message,
    )

    return ChatResponse(
        session_id=result["session_id"],
        reply=result["reply"],
        phase=result["phase"],
        question_count=result["question_count"],
        max_questions=result["max_questions"],
        difficulty=result["difficulty"],
        is_complete=result["is_complete"],
    )


# ---------------------------------------------------------------------------
# Generate post-interview report
# ---------------------------------------------------------------------------

@app.get("/report/{session_id}", response_model=ReportResponse)
def get_report(session_id: str) -> ReportResponse:
    """
    Generate and return the post-interview report for a completed session.
    Calls ReportGenerator via InterviewManager.

    Note: failure is detected via an empty `scores` dict, not via checking
    whether `report` is falsy. InterviewManager.get_report() always returns
    a non-empty *string* for `report` even on failure (e.g. "Session not
    found. Cannot generate report."), so checking `not result.get("report")`
    would never be True and the 404 branch would never fire. `scores` is the
    field that is reliably empty ({}) only on the failure path.
    """
    result = manager.get_report(session_id=session_id)

    if not result.get("scores"):
        raise HTTPException(status_code=404, detail="Session not found or report unavailable.")

    return ReportResponse(
        session_id=session_id,
        report=result["report"],
        scores=result["scores"],
    )