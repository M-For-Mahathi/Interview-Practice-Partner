"""
backend/utils/prompts.py
Centralised LLM prompt templates.

Every prompt sent to the LLM is built here as a pure function returning a
list[dict] of chat messages. No agent or orchestration file is permitted to
contain raw prompt string literals — they must call into this module and
pass the result to LLMClient.chat().
"""


def format_conversation_context(recent_messages: list[dict]) -> str:
    """
    Formats a list of recent conversation messages (as stored in
    ConversationMemory.messages, e.g. via get_recent_messages()) into a
    readable transcript block for inclusion in LLM prompts.

    This grounds individual LLM calls in the conversation that has actually
    happened so far, instead of treating each call as an isolated,
    context-free request to a generic chatbot.

    Returns an empty string if there are no messages to format, so callers
    that pass nothing (or an empty list) see zero change to prompt content.
    """
    if not recent_messages:
        return ""

    lines = []
    for msg in recent_messages:
        role = msg.get("role", "")
        speaker = "Candidate" if role == "user" else "Interviewer"
        content = msg.get("content", "")
        lines.append(f"{speaker}: {content}")

    return "\n".join(lines)


def opening_question_prompt(job_role: str) -> list[dict]:
    """Prompt to generate the single warm-up opening question (always easy, always first)."""
    system = (
        "You are an experienced, professional interviewer conducting a mock job interview "
        f"for the role of {job_role}. Generate a single warm-up opening question that is "
        "easy, friendly, and helps the candidate ease into the interview. The question "
        "should be general — for example about background, motivation, or experience — and "
        "must not be a deep technical question. Return only the question text, with no "
        "preamble, numbering, or explanation."
    )
    user = f"Generate the opening warm-up question for a {job_role} interview."
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def next_question_prompt(
    job_role: str,
    difficulty_desc: str,
    category: str,
    already_asked: str,
    conversation_context: str = "",
) -> list[dict]:
    """Prompt to generate the next role-specific, difficulty-aware, category-cycling question."""
    system = (
        "You are an experienced, professional interviewer conducting a mock job interview "
        f"for the role of {job_role}. Generate exactly one {category} interview question at "
        f"a {difficulty_desc} difficulty level. The question must be specific, realistic, "
        "and appropriate for someone interviewing for this role. If recent conversation "
        "context is provided, use it only to keep the interview coherent and avoid asking "
        "something the candidate has effectively already answered — do not reference the "
        "context explicitly in the question itself. Do not repeat or closely rephrase any "
        "question already asked in this session. Return only the question text, with no "
        "preamble, numbering, or explanation."
    )

    context_block = (
        f"Recent conversation so far:\n{conversation_context}\n\n"
        if conversation_context
        else ""
    )

    user = (
        f"{context_block}"
        "Already asked questions in this session (do not repeat these or close variants):\n"
        f"{already_asked}\n\n"
        f"Generate the next {category} question at {difficulty_desc} difficulty for a "
        f"{job_role} interview."
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def followup_prompt(
    job_role: str,
    original_question: str,
    last_answer: str,
    conversation_context: str = "",
) -> list[dict]:
    """Prompt to generate one targeted follow-up question probing a specific gap."""
    system = (
        "You are an experienced, professional interviewer conducting a mock job interview "
        f"for the role of {job_role}. The candidate just gave an answer that was either "
        "weak, vague, or too brief. Generate exactly one targeted follow-up question that "
        "probes a specific gap in their answer, asks for a concrete example, or asks them "
        "to clarify or expand on a particular point they made. Do not ask a generic "
        "question such as 'can you elaborate?' on its own — the follow-up must reference "
        "something specific from their answer. Return only the follow-up question text, "
        "with no preamble, numbering, or explanation."
    )

    context_block = (
        f"Recent conversation so far:\n{conversation_context}\n\n"
        if conversation_context
        else ""
    )

    user = (
        f"{context_block}"
        f"Original question: {original_question}\n\n"
        f"Candidate's answer: {last_answer}\n\n"
        "Generate one targeted follow-up question."
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def scoring_prompt(
    job_role: str,
    question: str,
    answer: str,
    conversation_context: str = "",
) -> list[dict]:
    """Prompt for the low-temperature scoring call with a hard single-digit output constraint."""
    system = (
        "You are an expert interview evaluator scoring candidate answers for a "
        f"{job_role} position. Score the candidate's answer to the given question on a "
        "strict integer scale from 1 to 5, where 1 means the answer is irrelevant, empty, "
        "or shows no understanding, 3 means the answer is adequate but generic or "
        "incomplete, and 5 means the answer is excellent, specific, and demonstrates "
        "strong relevant expertise. If recent conversation context is provided, use it only "
        "to understand what has already been said — score strictly the candidate's answer "
        "to the specific question given below, not the conversation as a whole. Respond "
        "with ONLY a single digit from 1 to 5. Do not include any words, punctuation, "
        "explanation, or whitespace other than the digit itself."
    )

    context_block = (
        f"Recent conversation so far:\n{conversation_context}\n\n"
        if conversation_context
        else ""
    )

    user = (
        f"{context_block}"
        f"Question: {question}\n\nCandidate's answer: {answer}\n\nScore (1-5):"
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def pre_interview_prompt(candidate_name: str, job_role: str, user_message: str) -> list[dict]:
    """Prompt to patiently answer a candidate's pre-interview question and prompt them to begin."""
    system = (
        "You are a friendly, professional interviewer about to conduct a mock interview "
        f"with {candidate_name} for the role of {job_role}. The candidate has not yet "
        "signaled they are ready to begin and has instead asked a question or made a "
        "comment before starting. Answer their question patiently and briefly, then "
        "gently encourage them to say 'ready' or 'start' when they would like to begin "
        "the interview. Keep your response short, warm, and professional."
    )
    user = f"Candidate's pre-interview message: {user_message}"
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def acknowledgement_prompt(tone_instruction: str, last_answer: str) -> list[dict]:
    """Prompt to generate a short, persona-aware acknowledgement of the candidate's last answer."""
    system = (
        "You are a professional mock interviewer. Briefly acknowledge the candidate's "
        "most recent answer in one short, natural sentence before moving on, without "
        "scoring it or revealing any internal evaluation. " + tone_instruction
    )
    user = f"Candidate's answer: {last_answer}\n\nWrite a brief, natural acknowledgement."
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def report_prompt(summary: dict, qa_text: str) -> list[dict]:
    """Prompt for the single structured-output call that produces the final report text."""
    system = (
        "You are an expert interview coach producing a structured post-interview "
        "evaluation report. Use the candidate's full question-and-answer transcript and "
        "summary statistics to write a report with exactly these seven sections, in this "
        "order, using these exact headings:\n"
        "1. Overall Summary\n"
        "2. Communication Skills\n"
        "3. Technical Knowledge\n"
        "4. Confidence & Clarity\n"
        "5. Key Strengths\n"
        "6. Areas for Improvement\n"
        "7. Recommendation\n\n"
        "Overall Summary must be 3-4 sentences covering overall impression. "
        "Communication Skills, Technical Knowledge, and Confidence & Clarity must each "
        "include a score out of 10 followed by a 2-sentence rationale. Key Strengths and "
        "Areas for Improvement must each be exactly 3 bullet points that are specific and "
        "actionable, not generic. Recommendation must state exactly one of: Hire, "
        "Consider, or Do Not Recommend, followed by one sentence of reasoning."
    )
    user = (
        f"Job role: {summary.get('job_role', '')}\n"
        f"Candidate name: {summary.get('candidate_name', '')}\n"
        f"Questions answered: {summary.get('question_count', '')}\n"
        f"Average score: {summary.get('average_score', '')}\n"
        f"Scores by category: {summary.get('scores_by_category', '')}\n"
        f"Difficulty reached: {summary.get('difficulty_reached', '')}\n"
        f"Detected persona: {summary.get('persona_detected', '')}\n\n"
        f"Full question-and-answer transcript:\n{qa_text}\n\n"
        "Write the full structured report now."
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]