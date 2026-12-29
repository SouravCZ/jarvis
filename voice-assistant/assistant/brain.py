"""Gemini LLM brain with chat session and error handling."""

import os
import socket
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

import config


class BrainError(RuntimeError):
    """Raised for configuration, network, or Gemini API errors."""


class Brain:
    """Manages the Gemini client, chat history, and tool-calling loop."""

    def __init__(self, tools: list | None = None) -> None:
        load_dotenv(config.BASE_DIR / ".env")
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key or api_key == "your_key":
            raise BrainError(
                "GEMINI_API_KEY is missing or still set to 'your_key' in .env. "
                "Add your free Gemini API key to voice-assistant/.env and try again."
            )

        self.client = genai.Client(api_key=api_key)
        self.tools = tools or []
        gen_config = types.GenerateContentConfig(
            system_instruction=config.SYSTEM_PROMPT,
            tools=self.tools if self.tools else None,
        )
        self.chat = self.client.chats.create(
            model=config.GEMINI_MODEL,
            config=gen_config,
        )

    def think(self, user_text: str) -> str:
        """Send user text to Gemini and return the assistant's reply."""
        last_api_error: errors.APIError | None = None
        for attempt in range(2):
            try:
                response = self.chat.send_message(user_text)
                return (response.text or "").strip() or "(empty response)"
            except errors.APIError as exc:
                last_api_error = exc
                if exc.code in (500, 503) and attempt == 0:
                    print("[brain] Gemini temporarily busy; retrying...")
                    time.sleep(1.5)
                    continue
                if exc.code == 429:
                    raise BrainError(
                        "Gemini API rate limit reached (429). Please wait a moment and try again."
                    ) from exc
                if exc.code in (401, 403):
                    raise BrainError(
                        "Gemini API key was rejected (unauthorized). Please check GEMINI_API_KEY in .env."
                    ) from exc
                if exc.code == 503:
                    raise BrainError(
                        "Gemini is temporarily busy right now (503). Please try again in a few seconds."
                    ) from exc
                raise BrainError(f"Gemini API error ({exc.code}): {exc.message}") from exc
            except (OSError, socket.gaierror, ConnectionError, TimeoutError) as exc:
                raise BrainError(
                    "No internet connection or network timeout while reaching Gemini. "
                    "Please check your connection and try again."
                ) from exc
            except Exception as exc:
                msg = str(exc).lower()
                if any(term in msg for term in ("connect", "network", "dns", "timeout", "name resolution")):
                    raise BrainError(
                        "No internet connection or network error while reaching Gemini. "
                        "Please check your connection and try again."
                    ) from exc
                raise BrainError(f"Unexpected error communicating with Gemini: {exc}") from exc

        raise BrainError(f"Gemini API error ({last_api_error.code}): {last_api_error.message}")
