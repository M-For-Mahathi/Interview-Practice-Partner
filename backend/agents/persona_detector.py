"""
backend/agents/persona_detector.py

Detects user personality from message patterns and updates memory.persona.

Responsibilities (from MASTER_IMPLEMENTATION_GUIDE Section 4 & 11):
  - detect(message, memory) -> str persona label
  - get_tone_instruction(persona) -> str used in LLM system prompt
  - Detects: normal, confused, chatty, efficient, edge_case
  - is_off_topic(message) -> bool
  - get_redirect_response() -> str

Does NOT:
  - Generate questions
  - Score answers
"""

import re

from backend.memory.conversation_memory import ConversationMemory

# Import off-topic keywords from config; fall back to defaults if not yet present.
try:
    from backend.config import OFF_TOPIC_KEYWORDS
except ImportError:
    OFF_TOPIC_KEYWORDS = [
        "weather", "food", "movie", "football", "cricket", "joke",
        "what time", "where are you", "are you human", "are you an ai",
        "tell me a story", "sing", "game", "play", "who are you", "what are you",
    ]

# Persona detection signals (from MASTER_IMPLEMENTATION_GUIDE Section 11)

_CONFUSED_SIGNALS = [
    "i don't know",
    "i dont know",
    "what do you mean",
    "confused",
    "help",
    "can you explain",
    "i'm not sure",
    "im not sure",
    "i am not sure",
    "don't understand",
    "dont understand",
]

# Word-count thresholds for chatty / efficient detection.
_CHATTY_WORD_THRESHOLD = 100   # > 100 words → chatty
_EFFICIENT_WORD_THRESHOLD = 5  # < 5 words  → efficient (after Q1)

# Tone instructions injected into LLM system prompt (never shown to user)

_TONE_INSTRUCTIONS: dict = {
    "normal": (
        "Use a professional, encouraging tone. Keep responses concise and focused."
    ),
    "confused": (
        "The candidate seems confused. Be extra patient and supportive. "
        "Re-explain the question in simpler terms if needed. "
        "Encourage them warmly without penalising confusion."
    ),
    "chatty": (
        "The candidate tends to give very long answers. Acknowledge their "
        "thoroughness in one brief, natural sentence, and gently note that "
        "more concise answers can also work well. Do NOT ask the candidate "
        "to summarise, restate, or re-answer anything — the interview is "
        "about to move to the next question immediately, so do not pose any "
        "question or request that expects a reply."
    ),
    "efficient": (
        "The candidate gives very brief answers. "
        "Probe for elaboration: ask for a specific example, metric, "
        "or step-by-step explanation to deepen their response."
    ),
    "edge_case": (
        "The candidate may be going off-topic or testing the system. "
        "Redirect professionally and firmly back to the interview. "
        "Do not break character. Do not acknowledge that you are an AI system."
    ),
}

_REDIRECT_RESPONSE = (
    "That's an interesting thought, but let's keep our focus on the interview. "
    "I'd love to hear your answer to the question I just asked. "
    "Could you please address that for me?"
)


def _contains_whole_phrase(text_lower: str, phrase: str) -> bool:
    """
    Returns True only if `phrase` appears in `text_lower` as a whole word/phrase
    match — not as a substring fragment of a larger word.

    This prevents false positives such as "sing" matching inside "using" or
    "processing", or "play" matching inside "display" or "played", which a
    naive `phrase in text_lower` check would incorrectly flag.
    """
    pattern = r"\b" + re.escape(phrase) + r"\b"
    return re.search(pattern, text_lower) is not None


class PersonaDetector:
    """
    Detects user personality type from message patterns and updates
    memory.persona in place. Provides tone instructions for LLM system prompts.

    All signatures match PROJECT_CONTRACT Section 4 exactly.
    """

    def __init__(self) -> None:
        # Purely algorithmic — no LLM client needed.
        pass

    # detect

    def detect(self, message: str, memory: ConversationMemory) -> str:
        """
        Detects persona from message patterns.
        Updates memory.persona in place.
        Returns detected persona label str.

        Detection priority (highest → lowest):
          1. edge_case  — off-topic keywords or gibberish
          2. confused   — confusion signals
          3. chatty     — answer > _CHATTY_WORD_THRESHOLD words
          4. efficient  — answer < _EFFICIENT_WORD_THRESHOLD words (after Q1)
          5. normal     — default

        Signature matches PROJECT_CONTRACT Section 4 exactly.
        """
        msg_lower = message.lower().strip()
        word_count = len(message.split())

        # 1. edge_case — off-topic or gibberish
        if self.is_off_topic(message):
            memory.persona = "edge_case"
            return "edge_case"

        # 2. confused
        if any(_contains_whole_phrase(msg_lower, signal) for signal in _CONFUSED_SIGNALS):
            memory.persona = "confused"
            return "confused"

        # 3. chatty
        if word_count > _CHATTY_WORD_THRESHOLD:
            memory.persona = "chatty"
            return "chatty"

        # 4. efficient (only meaningful after the opening question)
        if memory.question_count > 0 and word_count < _EFFICIENT_WORD_THRESHOLD:
            memory.persona = "efficient"
            return "efficient"

        # 5. default — normal
        memory.persona = "normal"
        return "normal"

    # is_off_topic

    def is_off_topic(self, message: str) -> bool:
        """
        Returns True if message matches any off-topic keyword from config.
        Case-insensitive WHOLE WORD / WHOLE PHRASE match (not substring).

        Using a plain substring check here is unsafe: short keywords like
        "sing", "play", or "game" are substrings of completely ordinary
        interview vocabulary ("using", "processing", "display", "played",
        "endgame", "gamification", etc.), which would otherwise cause the
        system to wrongly treat a legitimate, on-topic answer as off-topic
        and skip evaluating it entirely.

        Signature matches PROJECT_CONTRACT Section 4 exactly.
        """
        msg_lower = message.lower()
        return any(_contains_whole_phrase(msg_lower, keyword) for keyword in OFF_TOPIC_KEYWORDS)

    # get_redirect_response

    def get_redirect_response(self) -> str:
        """
        Returns a static polite redirect string.
        Signature matches PROJECT_CONTRACT Section 4 exactly.
        """
        return _REDIRECT_RESPONSE

    # get_tone_instruction

    def get_tone_instruction(self, persona: str) -> str:
        """
        Returns tone instruction string for the LLM system prompt.
        Valid persona values: "normal", "confused", "chatty", "efficient", "edge_case".
        Falls back to "normal" for unrecognised persona labels.

        Signature matches PROJECT_CONTRACT Section 4 exactly.
        """
        return _TONE_INSTRUCTIONS.get(persona, _TONE_INSTRUCTIONS["normal"])