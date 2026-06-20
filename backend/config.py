"""
Central runtime configuration for the Interview Practice Partner backend.

All constants are loaded from environment variables first (via .env, loaded
with python-dotenv) and fall back to the defaults defined in this file when
the corresponding environment variable is not set. Agent and orchestration
code MUST import constants from this module rather than hardcoding values.
"""

import os
from dotenv import load_dotenv

load_dotenv()


def _get_env_int(key: str, default: int) -> int:
    value = os.getenv(key)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _get_env_float(key: str, default: float) -> float:
    value = os.getenv(key)
    if value is None or value.strip() == "":
        return default
    try:
        return float(value)
    except ValueError:
        return default


# Interview length
MAX_QUESTIONS: int = _get_env_int("MAX_QUESTIONS", 8)

# Follow-up decision thresholds
FOLLOW_UP_SCORE_THRESHOLD: int = _get_env_int("FOLLOW_UP_SCORE_THRESHOLD", 2)
FOLLOW_UP_WORD_THRESHOLD: int = _get_env_int("FOLLOW_UP_WORD_THRESHOLD", 25)

# Adaptive difficulty thresholds
DIFFICULTY_ESCALATE_THRESHOLD: float = _get_env_float("DIFFICULTY_ESCALATE_THRESHOLD", 4.0)
DIFFICULTY_EASE_THRESHOLD: float = _get_env_float("DIFFICULTY_EASE_THRESHOLD", 2.0)
DIFFICULTY_WINDOW: int = _get_env_int("DIFFICULTY_WINDOW", 2)

# LLM call temperatures
LLM_DEFAULT_TEMPERATURE: float = _get_env_float("LLM_DEFAULT_TEMPERATURE", 0.7)
LLM_SCORING_TEMPERATURE: float = _get_env_float("LLM_SCORING_TEMPERATURE", 0.1)
LLM_REPORT_TEMPERATURE: float = _get_env_float("LLM_REPORT_TEMPERATURE", 0.5)

# LLM token limits
LLM_MAX_TOKENS: int = _get_env_int("LLM_MAX_TOKENS", 1024)
LLM_REPORT_MAX_TOKENS: int = _get_env_int("LLM_REPORT_MAX_TOKENS", 2048)

# Conversation context window passed to the LLM
CONTEXT_WINDOW: int = _get_env_int("CONTEXT_WINDOW", 6)

# Question category rotation (fixed list, not environment-overridable)
CATEGORY_CYCLE: list[str] = ["technical", "behavioural", "situational"]

# Off-topic detection keywords (fixed list, not environment-overridable)
OFF_TOPIC_KEYWORDS: list[str] = [
    "weather",
    "food",
    "movie",
    "football",
    "cricket",
    "joke",
    "what time",
    "where are you",
    "are you human",
    "are you an ai",
    "tell me a story",
    "sing",
    "game",
    "play",
    "who are you",
    "what are you",
]