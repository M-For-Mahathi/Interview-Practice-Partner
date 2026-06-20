"""
backend/agents/report_generator.py

Produces the final post-interview report from completed session data.

Responsibilities (from MASTER_IMPLEMENTATION_GUIDE Section 4 & 12):
  - generate_report(memory) -> str (formatted report text)
  - Builds the full QA transcript from memory.answer_records
  - Single LLM call with structured output format instructions

Does NOT:
  - Score individual answers
  - Access session registry
"""

from backend.memory.conversation_memory import ConversationMemory
from backend.utils.llm_client import LLMClient

try:
    from backend.utils.prompts import report_prompt
except ImportError:
    report_prompt = None  # type: ignore[assignment]

try:
    from backend.config import LLM_REPORT_TEMPERATURE, LLM_REPORT_MAX_TOKENS
except ImportError:
    LLM_REPORT_TEMPERATURE: float = 0.5
    LLM_REPORT_MAX_TOKENS: int = 2048


class ReportGenerator:
    """
    Generates the structured post-interview evaluation report.

    Called only when the frontend's "Generate Report" button is clicked.
    Never called automatically.

    Report sections (enforced via prompt — MASTER_IMPLEMENTATION_GUIDE Section 12):
      1. Overall Summary (3–4 sentences)
      2. Communication Skills (score /10 + 2-sentence rationale)
      3. Technical Knowledge (score /10 + 2-sentence rationale)
      4. Confidence & Clarity (score /10 + 2-sentence rationale)
      5. Key Strengths (3 specific bullet points)
      6. Areas for Improvement (3 actionable bullet points)
      7. Recommendation (Hire / Consider / Do Not Recommend + 1 sentence)

    All signatures match PROJECT_CONTRACT Section 4 exactly.
    """

    def __init__(self, llm_client: LLMClient) -> None:
        self._llm = llm_client

    # generate_report

    def generate_report(self, memory: ConversationMemory) -> str:
        """
        Calls memory.summary_for_report() to gather session data.
        Builds a full QA transcript string.
        Makes one LLM call with structured output format instructions.
        Returns formatted report string.

        Signature matches PROJECT_CONTRACT Section 4 exactly.
        """
        summary = memory.summary_for_report()

        # Build the full QA transcript from answer_records.
        qa_lines = []
        for idx, record in enumerate(summary["answer_records"], start=1):
            qa_lines.append(f"Q{idx} [{record['category'].upper()}]: {record['question']}")
            qa_lines.append(f"A{idx}: {record['answer']}")
            qa_lines.append(f"Score: {record['score']}/5")
            if record["follow_up_asked"] and record["follow_up_answer"]:
                qa_lines.append(f"Follow-up answer: {record['follow_up_answer']}")
            qa_lines.append("")  # blank line between QA pairs

        qa_text = "\n".join(qa_lines).strip()

        messages = report_prompt(summary=summary, qa_text=qa_text)

        report = self._llm.chat(
            messages,
            temperature=LLM_REPORT_TEMPERATURE,
            max_tokens=LLM_REPORT_MAX_TOKENS,
        ).strip()

        return report