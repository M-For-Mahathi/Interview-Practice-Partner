"""
frontend/app.py
Streamlit frontend for the Interview Practice Partner.
Three logical pages controlled by st.session_state.phase:
  - "setup"    : name + job role entry
  - interview  : "intro" | "questioning" | "wrap_up"
  - "complete" : report generation
"""

import httpx
import streamlit as st

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BACKEND_URL = "http://127.0.0.1:8000"
REQUEST_TIMEOUT = 30
REPORT_TIMEOUT = 120

DIFF_LABEL = {1: "🟢 Easy", 2: "🟡 Medium", 3: "🔴 Hard"}

INTERVIEW_PHASES = ("intro", "questioning", "wrap_up")

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------

def _init_state() -> None:
    """Initialise every session state key defined in the contract."""
    defaults: dict = {
        "session_id": None,
        "messages": [],
        "phase": "setup",
        "question_count": 0,
        "max_questions": 8,
        "difficulty": 2,
        "report": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def _render_sidebar() -> None:
    with st.sidebar:
        st.markdown("## 🎯 Interview Practice Partner")
        st.divider()

        phase = st.session_state.phase
        question_count = st.session_state.question_count
        max_questions = st.session_state.max_questions
        difficulty = st.session_state.difficulty

        st.markdown(f"**Phase:** {phase.replace('_', ' ').title()}")
        st.markdown(f"**Questions:** {question_count}/{max_questions}")
        st.markdown(f"**Difficulty:** {DIFF_LABEL.get(difficulty, '🟡 Medium')}")
        st.divider()

        if st.button("🔄 Reset / Start Over", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()


# ---------------------------------------------------------------------------
# Page 1: Setup
# ---------------------------------------------------------------------------

def _page_setup() -> None:
    st.title("🎯 Interview Practice Partner")
    st.caption("AI-powered mock interviews · Adaptive difficulty · Personalised feedback")

    st.subheader("Start Your Mock Interview")

    name = st.text_input("Your Name", placeholder="e.g. Priya Sharma")
    role = st.text_input("Job Role", placeholder="e.g. Backend Developer")

    st.info(
        "💡 Role suggestions: Software Engineer, Data Analyst, Product Manager, "
        "Frontend Developer, DevOps Engineer, Machine Learning Engineer"
    )

    if st.button("🎯 Start Interview", type="primary", use_container_width=True):
        if not name.strip() or not role.strip():
            st.error("Please enter both your name and the job role to continue.")
            return

        with st.spinner("Setting up your interview..."):
            try:
                response = httpx.post(
                    f"{BACKEND_URL}/start",
                    json={"job_role": role.strip(), "candidate_name": name.strip()},
                    timeout=REQUEST_TIMEOUT,
                )
                response.raise_for_status()
                data = response.json()

                st.session_state.session_id = data["session_id"]
                st.session_state.phase = "intro"
                st.session_state.messages = [
                    {"role": "assistant", "content": data["greeting"]}
                ]
                st.rerun()

            except Exception as exc:
                st.error(f"Could not connect to backend: {exc}")


# ---------------------------------------------------------------------------
# Page 2: Interview
# ---------------------------------------------------------------------------

def _page_interview() -> None:
    phase = st.session_state.phase
    question_count = st.session_state.question_count
    max_questions = st.session_state.max_questions
    difficulty = st.session_state.difficulty

    # Progress bar
    progress_value = question_count / max_questions if max_questions > 0 else 0
    st.progress(
        progress_value,
        text=f"Question {question_count} of {max_questions}",
    )

    # Metric cards
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Questions", f"{question_count}/{max_questions}")
    with col2:
        diff_label = DIFF_LABEL.get(difficulty, "🟡 Medium")
        st.metric("Difficulty", diff_label)
    with col3:
        st.metric("Status", phase.replace("_", " ").title())

    st.divider()

    # Chat message history
    for msg in st.session_state.messages:
        role = msg["role"]
        avatar = "🧑" if role == "user" else "🤖"
        with st.chat_message(role, avatar=avatar):
            st.markdown(msg["content"])

    # Chat input
    prompt = st.chat_input("Type your answer here...", disabled=False)

    if prompt:
        # Append and display user message immediately
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="🧑"):
            st.markdown(prompt)

        # Get agent reply
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Thinking..."):
                try:
                    response = httpx.post(
                        f"{BACKEND_URL}/chat",
                        json={
                            "session_id": st.session_state.session_id,
                            "message": prompt,
                        },
                        timeout=REQUEST_TIMEOUT,
                    )
                    response.raise_for_status()
                    data = response.json()

                    reply = data["reply"]
                    st.markdown(reply)

                    # Update session state
                    st.session_state.messages.append(
                        {"role": "assistant", "content": reply}
                    )
                    st.session_state.phase = data["phase"]
                    st.session_state.question_count = data["question_count"]
                    st.session_state.max_questions = data["max_questions"]
                    st.session_state.difficulty = data["difficulty"]

                    if data.get("is_complete"):
                        st.rerun()

                except Exception as exc:
                    error_msg = f"Something went wrong: {exc}"
                    st.error(error_msg)
                    st.session_state.messages.append(
                        {"role": "assistant", "content": error_msg}
                    )


# ---------------------------------------------------------------------------
# Page 3: Complete / Report
# ---------------------------------------------------------------------------

def _page_complete() -> None:
    # Show final chat message
    for msg in st.session_state.messages:
        role = msg["role"]
        avatar = "🧑" if role == "user" else "🤖"
        with st.chat_message(role, avatar=avatar):
            st.markdown(msg["content"])

    report = st.session_state.report

    if report is None:
        if st.button("📊 Generate My Report", type="primary", use_container_width=True):
            with st.spinner("Generating your personalised feedback report..."):
                try:
                    response = httpx.get(
                        f"{BACKEND_URL}/report/{st.session_state.session_id}",
                        timeout=REPORT_TIMEOUT,
                    )
                    response.raise_for_status()
                    data = response.json()

                    st.session_state.report = data["report"]
                    st.rerun()

                except Exception as exc:
                    st.error(f"Could not generate report: {exc}")
    else:
        st.subheader("📊 Your Interview Report")
        st.markdown(
            f"""
            <div style="
                background-color: #1e1e2e;
                border: 1px solid #3a3a5c;
                border-radius: 8px;
                padding: 1.5rem 2rem;
                font-size: 0.95rem;
                line-height: 1.7;
            ">
            {report.replace(chr(10), '<br>')}
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button("🎯 Start New Interview", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()


# ---------------------------------------------------------------------------
# Main router
# ---------------------------------------------------------------------------

def main() -> None:
    st.set_page_config(
        page_title="Interview Practice Partner",
        page_icon="🎯",
        layout="centered",
        initial_sidebar_state="expanded",
    )

    _init_state()
    _render_sidebar()

    phase = st.session_state.phase

    if phase == "setup":
        _page_setup()
    elif phase in INTERVIEW_PHASES:
        _page_interview()
    elif phase == "complete":
        _page_complete()
    else:
        # Fallback for unexpected phase values
        st.error(f"Unexpected phase: {phase!r}. Please reset and start over.")
        if st.button("Reset"):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()


if __name__ == "__main__":
    main()