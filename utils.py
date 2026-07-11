"""
utils.py
--------
Shared helper utilities: logging setup, rate limiting, admin checks,
markdown escaping, and small decorators used across handlers.
"""

import logging
import os
import time
from collections import defaultdict, deque
from functools import wraps
from typing import Callable

import config

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------


def setup_logging() -> logging.Logger:
    """
    Configure application-wide logging: a rotating console handler plus a
    persistent file handler under logs/bot.log.
    """
    os.makedirs(config.LOG_DIR, exist_ok=True)

    logger = logging.getLogger("telegram_ai_bot")
    logger.setLevel(getattr(logging, config.LOG_LEVEL.upper(), logging.INFO))

    # Avoid duplicate handlers if setup_logging() is called more than once
    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(config.LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    # Quiet down noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.WARNING)

    return logger


logger = setup_logging()

# ---------------------------------------------------------------------------
# Rate limiting (simple in-memory sliding window, per user)
# ---------------------------------------------------------------------------

_user_message_times: dict[int, deque] = defaultdict(deque)


def is_rate_limited(user_id: int) -> bool:
    """
    Return True if the user has exceeded RATE_LIMIT_MESSAGES within the
    configured RATE_LIMIT_WINDOW_SECONDS sliding window.
    """
    now = time.time()
    window_start = now - config.RATE_LIMIT_WINDOW_SECONDS
    timestamps = _user_message_times[user_id]

    # Drop timestamps that fall outside the current window
    while timestamps and timestamps[0] < window_start:
        timestamps.popleft()

    if len(timestamps) >= config.RATE_LIMIT_MESSAGES:
        return True

    timestamps.append(now)
    return False


# ---------------------------------------------------------------------------
# Admin check
# ---------------------------------------------------------------------------


def is_admin(user_id: int) -> bool:
    """Check whether a given Telegram user ID is configured as an admin."""
    return user_id in config.ADMIN_IDS


def admin_only(func: Callable) -> Callable:
    """Decorator that restricts a handler to admin users only."""

    @wraps(func)
    async def wrapper(update, context, *args, **kwargs):
        user = update.effective_user
        if not user or not is_admin(user.id):
            if update.message:
                await update.message.reply_text(
                    "⛔ This command is restricted to bot administrators."
                )
            logger.warning("Unauthorized admin command attempt by user %s", user.id if user else "unknown")
            return
        return await func(update, context, *args, **kwargs)

    return wrapper


# ---------------------------------------------------------------------------
# Markdown helpers
# ---------------------------------------------------------------------------

_MARKDOWN_V2_SPECIAL_CHARS = r"_*[]()~`>#+-=|{}.!"


def escape_markdown_v2(text: str) -> str:
    """Escape special characters for Telegram's MarkdownV2 parse mode."""
    for char in _MARKDOWN_V2_SPECIAL_CHARS:
        text = text.replace(char, f"\\{char}")
    return text


def chunk_text(text: str, limit: int = 4000) -> list[str]:
    """
    Telegram messages are capped at ~4096 characters. Split long AI
    responses into safe chunks without breaking in the middle of a line.
    """
    if len(text) <= limit:
        return [text]

    chunks = []
    current = ""
    for line in text.split("\n"):
        if len(current) + len(line) + 1 > limit:
            chunks.append(current)
            current = line
        else:
            current = f"{current}\n{line}" if current else line
    if current:
        chunks.append(current)
    return chunks
