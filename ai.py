"""
ai.py
-----
Thin client around the Groq chat-completions API (OpenAI-compatible schema).
Handles conversation-memory formatting, retries/auto-reconnect on transient
network failures, and token usage extraction.
"""

import asyncio
from typing import NamedTuple, Optional

import httpx

import config
from utils import logger


class AIResponse(NamedTuple):
    text: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class AIRequestError(Exception):
    """Raised when the AI provider cannot be reached or returns an error."""


def _build_messages(history: list[tuple[str, str]], user_message: str) -> list[dict]:
    """
    Build the OpenAI-style messages array: system prompt, then alternating
    user/assistant turns pulled from conversation memory, then the new message.
    """
    messages = [{"role": "system", "content": config.SYSTEM_PROMPT}]
    for past_message, past_response in history:
        messages.append({"role": "user", "content": past_message})
        messages.append({"role": "assistant", "content": past_response})
    messages.append({"role": "user", "content": user_message})
    return messages


async def get_ai_response(
    user_message: str, history: Optional[list[tuple[str, str]]] = None
) -> AIResponse:
    """
    Send the user's message (plus recent history) to Groq and return the
    assistant's reply along with token usage. Retries transient failures
    with exponential backoff (auto-reconnect).
    """
    history = history or []
    payload = {
        "model": config.GROQ_MODEL,
        "messages": _build_messages(history, user_message),
        "temperature": config.AI_TEMPERATURE,
        "max_tokens": config.AI_MAX_TOKENS,
    }
    headers = {
        "Authorization": f"Bearer {config.GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    last_error: Optional[Exception] = None

    for attempt in range(1, config.AI_MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=config.AI_TIMEOUT_SECONDS) as client:
                response = await client.post(config.GROQ_API_URL, json=payload, headers=headers)

            if response.status_code == 200:
                data = response.json()
                choice = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})
                logger.info(
                    "AI response received (attempt %d) | tokens: %s",
                    attempt,
                    usage,
                )
                return AIResponse(
                    text=choice.strip(),
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                    total_tokens=usage.get("total_tokens", 0),
                )

            if response.status_code == 429:
                logger.warning("Groq API rate limited us (attempt %d)", attempt)
                last_error = AIRequestError("Rate limited by AI provider.")
            else:
                logger.error(
                    "Groq API error %s (attempt %d): %s",
                    response.status_code,
                    attempt,
                    response.text[:500],
                )
                last_error = AIRequestError(f"AI provider returned status {response.status_code}")

        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            logger.warning("Network issue talking to Groq (attempt %d): %s", attempt, exc)
            last_error = exc
        except Exception as exc:  # noqa: BLE001 - we want to catch and retry broadly here
            logger.exception("Unexpected error calling Groq API (attempt %d)", attempt)
            last_error = exc

        # Exponential backoff before the next retry (auto-reconnect behavior)
        if attempt < config.AI_MAX_RETRIES:
            await asyncio.sleep(2 ** (attempt - 1))

    raise AIRequestError(f"AI provider unavailable after {config.AI_MAX_RETRIES} attempts") from last_error
