"""
LLMClient — the single wrapper for all LLM API calls.

This is the ONLY file in the codebase that imports the Groq SDK.

Responsibilities:
- Load API key and model from environment
- Expose chat(messages, temperature, max_tokens) -> str
- Return "[LLM Error: ...]" on failure instead of raising exceptions
"""

import os
from typing import Any

from dotenv import load_dotenv

load_dotenv()

# Only this file imports Groq.
try:
    from groq import Groq

    _GROQ_AVAILABLE = True
except ImportError:
    Groq = None  # type: ignore
    _GROQ_AVAILABLE = False


class LLMClient:
    """Thin wrapper around the Groq Chat Completions API."""

    DEFAULT_MODEL = "llama-3.3-70b-versatile"

    def __init__(self) -> None:
        self.api_key = os.getenv("GROQ_API_KEY", "").strip()
        self.model = os.getenv("GROQ_MODEL", self.DEFAULT_MODEL)

        self.client = None

        if _GROQ_AVAILABLE and self.api_key:
            self.client = Groq(api_key=self.api_key)

    def chat(
        self,
        messages: list[dict[str, Any]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """
        Sends a chat completion request to Groq.

        Args:
            messages: OpenAI/Groq-style message list.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens to generate.

        Returns:
            Assistant response as a string, or
            "[LLM Error: ...]" if the request fails.
        """

        if not _GROQ_AVAILABLE:
            return "[LLM Error: groq package is not installed.]"

        if self.client is None:
            return "[LLM Error: GROQ_API_KEY is missing or invalid.]"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            content = response.choices[0].message.content
            return content if content is not None else ""

        except Exception as e:
            return f"[LLM Error: {e}]"