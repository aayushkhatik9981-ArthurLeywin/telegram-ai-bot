"""
config.py
---------
Centralized configuration for the Telegram AI Bot.
All secrets and tunables are loaded from environment variables (.env file)
so nothing sensitive is hard-coded into the source.
"""

import os
from dotenv import load_dotenv

# Load variables from a local .env file (if present)
load_dotenv()


def _get_int_list(env_name: str) -> list[int]:
    """Parse a comma-separated list of ints from an env var (e.g. admin IDs)."""
    raw = os.getenv(env_name, "")
    ids = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            ids.append(int(part))
    return ids


def _get_bool(env_name: str, default: bool = False) -> bool:
    raw = os.getenv(env_name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


# ---------------------------------------------------------------------------
# Core credentials
# ---------------------------------------------------------------------------
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")

# ---------------------------------------------------------------------------
# AI configuration
# ---------------------------------------------------------------------------
GROQ_API_URL: str = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
AI_TEMPERATURE: float = float(os.getenv("AI_TEMPERATURE", "0.7"))
AI_MAX_TOKENS: int = int(os.getenv("AI_MAX_TOKENS", "1024"))
AI_TIMEOUT_SECONDS: int = int(os.getenv("AI_TIMEOUT_SECONDS", "30"))
AI_MAX_RETRIES: int = int(os.getenv("AI_MAX_RETRIES", "3"))

SYSTEM_PROMPT: str = os.getenv(
    "SYSTEM_PROMPT",
    "You are a helpful, friendly AI assistant living inside a Telegram bot. "
    "You can answer questions, explain programming concepts, write and debug "
    "code, summarize text, translate languages, solve math problems, generate "
    "study notes, and discuss general knowledge topics. Format code using "
    "Markdown code blocks. Keep answers clear and to the point.",
)

# Number of previous message pairs to keep as conversation memory per user
MAX_HISTORY_MESSAGES: int = int(os.getenv("MAX_HISTORY_MESSAGES", "10"))

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DB_PATH: str = os.getenv("DB_PATH", "bot_database.db")

# ---------------------------------------------------------------------------
# Admins (comma-separated Telegram user IDs, e.g. "111111,222222")
# ---------------------------------------------------------------------------
ADMIN_IDS: list[int] = _get_int_list("ADMIN_IDS")

# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------
RATE_LIMIT_MESSAGES: int = int(os.getenv("RATE_LIMIT_MESSAGES", "10"))
RATE_LIMIT_WINDOW_SECONDS: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_DIR: str = os.getenv("LOG_DIR", "logs")
LOG_FILE: str = os.path.join(LOG_DIR, "bot.log")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------
DEBUG: bool = _get_bool("DEBUG", False)


def validate_config() -> None:
    """Raise a clear error early if required secrets are missing."""
    missing = []
    if not BOT_TOKEN:
        missing.append("BOT_TOKEN")
    if not GROQ_API_KEY:
        missing.append("GROQ_API_KEY")
    if missing:
        raise EnvironmentError(
            f"Missing required environment variable(s): {', '.join(missing)}. "
            "Copy .env.example to .env and fill in the values."
        )
