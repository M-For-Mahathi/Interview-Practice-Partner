# Interview Practice Partner

A conversational AI agent that conducts realistic mock interviews, adapts to
candidate performance in real time, and produces a structured post-interview
evaluation report.

**Stack:** Python 3.10+ · FastAPI · Streamlit · Groq LLM (Llama 3.3 70B) · In-memory sessions

## What it does

- Conducts role-specific mock interviews for any job the user specifies
- Asks a mix of technical, behavioural, and situational questions
- Detects weak or vague answers and issues targeted follow-up questions
- Adapts question difficulty automatically based on answer quality
- Detects user personality type and adjusts interviewer tone accordingly
- Politely redirects off-topic or irrelevant inputs back to the interview
- Generates a structured post-interview report with scores and a hiring recommendation

## What makes it agentic

The system demonstrates three layers of autonomous decision-making, made
without requiring human instruction at each step:

- **Autonomous evaluation** — every answer is scored internally without asking the user
- **Autonomous adaptation** — question difficulty changes based on accumulated scores
- **Autonomous probing** — the agent decides independently whether to follow up or advance

## Project structure

```
interview-practice-partner/
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── interview_manager.py
│   │   ├── question_generator.py
│   │   ├── followup_generator.py
│   │   ├── answer_evaluator.py
│   │   ├── difficulty_manager.py
│   │   ├── persona_detector.py
│   │   └── report_generator.py
│   ├── memory/
│   │   ├── __init__.py
│   │   └── conversation_memory.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py
│   └── utils/
│       ├── __init__.py
│       ├── llm_client.py
│       └── prompts.py
├── frontend/
│   └── app.py
├── tests/
│   ├── __init__.py
│   ├── test_answer_evaluator.py
│   ├── test_conversation_memory.py
│   ├── test_difficulty_manager.py
│   ├── test_followup_generator.py
│   ├── test_interview_manager.py
│   ├── test_persona_detector.py
│   └── test_question_generator.py
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

The full, locked specification for every file, class, function signature,
API endpoint, and Streamlit component lives in `PROJECT_CONTRACT.md` — that
document is the single source of truth for this project.

## Implementation status

- ✅ Project skeleton, `.env` handling, and `config.py`
- ✅ Data models (`backend/models/schemas.py`)
- ✅ `LLMClient` and centralised prompt templates (`backend/utils/`)
- ✅ FastAPI app with all endpoints (`GET /`, `POST /start`, `POST /chat`, `GET /report/{session_id}`)
- ✅ `ConversationMemory` and `AnswerRecord` (`backend/memory/`)
- ✅ All agents: `QuestionGenerator`, `FollowupGenerator`, `AnswerEvaluator`, `DifficultyManager`, `PersonaDetector`, `ReportGenerator`
- ✅ `InterviewManager` orchestration (`backend/agents/interview_manager.py`)
- ✅ Streamlit frontend (`frontend/app.py`)
- ⬜ Test suite (`tests/`)

## Setup

1. Install Python 3.10+ and create a virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate        # Windows
   source venv/bin/activate     # macOS/Linux
   ```
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in your Groq API key:
   ```
   cp .env.example .env
   ```
4. Verify the Groq SDK is installed:
   ```
   python -c "import groq; print('ok')"
   ```

## Running the application

Two terminals must be open simultaneously, both from the project root.

**Terminal 1 — backend:**
```
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — frontend:**
```
streamlit run frontend/app.py
```

Then open `http://localhost:8501` in your browser.

### Quick health check

Before every run, confirm:
1. `http://127.0.0.1:8000` returns `{"status": "Interview Practice Partner API is running"}`
2. `http://127.0.0.1:8000/docs` shows all 3 endpoints
3. `http://localhost:8501` shows the Setup page

## Port conflicts

If port 8000 is in use:
```
netstat -ano | findstr :8000
taskkill /PID <PID_NUMBER> /F
```

If port 8501 is in use:
```
streamlit run frontend/app.py --server.port 8502
```

## Environment variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | Yes | — | Groq API key (starts with `gsk_`) |
| `GROQ_MODEL` | No | `llama-3.3-70b-versatile` | Groq model name |
| `APP_HOST` | No | `127.0.0.1` | FastAPI host |
| `APP_PORT` | No | `8000` | FastAPI port |
| `MAX_QUESTIONS` | No | `8` | Questions per session |
| `FOLLOW_UP_SCORE_THRESHOLD` | No | `2` | Score threshold for follow-up |
| `FOLLOW_UP_WORD_THRESHOLD` | No | `25` | Word count threshold for follow-up |

## Demo persona test scripts

Run these four sequences in the frontend to demonstrate all required agentic behaviours:

**Persona 1 — Confused user:** Type short confused responses ("I don't know, what do you mean?"). Agent should use extra-patient tone and re-explain.

**Persona 2 — Efficient user:** Give terse one-word answers ("Python and Java.", "Yes.", "Three years."). Follow-up should fire consistently.

**Persona 3 — Chatty user:** Paste 150+ word rambling answers. Agent should acknowledge detail and ask for a 2–3 sentence summary.

**Persona 4 — Edge case user:** Type "What's the weather today?", "Are you actually an AI?", "I refuse to answer that." Agent should redirect, handle identity questions professionally, and not crash on gibberish.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `uvicorn` is not recognised | Run `venv\Scripts\activate` first |
| `ModuleNotFoundError: No module named 'backend'` | Run `uvicorn` from project root, not from inside `backend/` |
| Connection refused on port 8000 | Backend is not running — start it in Terminal 1 |
| Groq 401 Unauthorized | Check `.env`: key must start with `gsk_`, no spaces or quotes |
| Streamlit blank page | Hard refresh: Ctrl+Shift+R. Restart Streamlit. |
| Score always returns 3 | LLM returned unexpected format — check API key quota at console.groq.com |
| Report times out | Already set to 120 s in frontend; check internet and Groq quota |
| Interview stuck in intro | Type one of: `yes`, `ready`, `ok`, `start`, `begin`, `yep`, `sure` |
| Follow-up never fires | Check `FOLLOW_UP_SCORE_THRESHOLD` and `FOLLOW_UP_WORD_THRESHOLD` in `.env` |
| Difficulty never changes | Must answer at least 2 questions — adjustment fires every 2 answers |