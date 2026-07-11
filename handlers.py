"""
handlers.py
-----------
All Telegram command handlers, message handlers, callback-query handlers,
and the global error handler live here.
"""

from telegram import Update
from telegram.constants import ChatAction, ParseMode
from telegram.ext import ContextTypes

import config
import database as db
from ai import AIRequestError, get_ai_response
from keyboards import confirm_reset_keyboard, main_menu_keyboard
from utils import chunk_text, is_admin, is_rate_limited, logger

# ---------------------------------------------------------------------------
# /start
# ---------------------------------------------------------------------------


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    is_new = db.upsert_user(user.id, user.username, user.first_name)

    if is_new:
        logger.info("New user joined: %s (id=%s)", user.username or user.first_name, user.id)

    welcome_text = (
        f"👋 Hi *{user.first_name}*, I'm your AI Assistant!\n\n"
        "I can help you with:\n"
        "• Answering questions\n"
        "• Explaining programming concepts\n"
        "• Writing & debugging code\n"
        "• Summarizing text\n"
        "• Translating languages\n"
        "• Solving math problems\n"
        "• Generating study notes\n"
        "• General knowledge\n\n"
        "Just send me a message to get started, or use the menu below."
    )
    await update.message.reply_text(
        welcome_text, parse_mode=ParseMode.MARKDOWN, reply_markup=main_menu_keyboard()
    )
    logger.info("/start used by user %s", user.id)


# ---------------------------------------------------------------------------
# /help
# ---------------------------------------------------------------------------

HELP_TEXT = (
    "*Available Commands*\n\n"
    "/start – Welcome message & main menu\n"
    "/help – Show this help message\n"
    "/about – About this bot\n"
    "/reset – Clear your conversation memory\n"
    "/stats – Show your personal usage stats\n\n"
    "*Admin Commands*\n"
    "/adminstats – Bot-wide usage statistics\n\n"
    "Just type any message and I'll respond using AI — no command needed!"
)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT, parse_mode=ParseMode.MARKDOWN)
    logger.info("/help used by user %s", update.effective_user.id)


# ---------------------------------------------------------------------------
# /about
# ---------------------------------------------------------------------------

ABOUT_TEXT = (
    "*🤖 AI Telegram Assistant*\n\n"
    "A production-ready AI chatbot built with:\n"
    "• Python & python-telegram-bot\n"
    "• Groq AI for lightning-fast inference\n"
    "• SQLite for persistence\n\n"
    "Built with a modular, clean architecture and ready to deploy on Render.\n"
    "Source available on GitHub."
)


async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(ABOUT_TEXT, parse_mode=ParseMode.MARKDOWN)
    logger.info("/about used by user %s", update.effective_user.id)


# ---------------------------------------------------------------------------
# /reset
# ---------------------------------------------------------------------------


async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Are you sure you want to clear your conversation memory?",
        reply_markup=confirm_reset_keyboard(),
    )


async def reset_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    if query.data == "confirm_reset":
        deleted = db.clear_history(user_id)
        await query.edit_message_text(f"🧹 Conversation memory cleared ({deleted} messages removed).")
        logger.info("User %s reset their conversation history (%d rows)", user_id, deleted)
    else:
        await query.edit_message_text("Reset cancelled. Your conversation memory is untouched.")


# ---------------------------------------------------------------------------
# /stats (per-user)
# ---------------------------------------------------------------------------


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    message_count = db.get_message_count(user_id)
    tokens_used = db.get_user_token_usage(user_id)
    user_row = db.get_user(user_id)
    join_date = user_row["join_date"][:10] if user_row else "unknown"

    text = (
        "*📊 Your Stats*\n\n"
        f"Joined: `{join_date}`\n"
        f"Messages exchanged: `{message_count}`\n"
        f"Tokens used: `{tokens_used}`"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)


# ---------------------------------------------------------------------------
# /adminstats (admin-only, bot-wide)
# ---------------------------------------------------------------------------


async def admin_stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("⛔ This command is restricted to bot administrators.")
        logger.warning("Unauthorized /adminstats attempt by user %s", user_id)
        return

    total_users = db.get_total_user_count()
    active_users = db.get_active_user_count(hours=24)
    total_tokens = db.get_total_tokens_used()

    text = (
        "*🛠 Admin Statistics*\n\n"
        f"Total users: `{total_users}`\n"
        f"Active in last 24h: `{active_users}`\n"
        f"Total tokens used: `{total_tokens}`"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)
    logger.info("/adminstats viewed by admin %s", user_id)


# ---------------------------------------------------------------------------
# Callback query router (menu buttons)
# ---------------------------------------------------------------------------


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    if query.data == "menu_help":
        await query.message.reply_text(HELP_TEXT, parse_mode=ParseMode.MARKDOWN)
    elif query.data == "menu_about":
        await query.message.reply_text(ABOUT_TEXT, parse_mode=ParseMode.MARKDOWN)
    elif query.data == "menu_reset":
        await query.message.reply_text(
            "Are you sure you want to clear your conversation memory?",
            reply_markup=confirm_reset_keyboard(),
        )
    elif query.data == "menu_stats":
        user_id = query.from_user.id
        message_count = db.get_message_count(user_id)
        tokens_used = db.get_user_token_usage(user_id)
        await query.message.reply_text(
            f"*📊 Your Stats*\n\nMessages: `{message_count}`\nTokens used: `{tokens_used}`",
            parse_mode=ParseMode.MARKDOWN,
        )


# ---------------------------------------------------------------------------
# Main AI chat handler (plain text messages)
# ---------------------------------------------------------------------------


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    user_message = update.message.text

    # Ensure the user exists in the DB (covers users who never ran /start)
    db.upsert_user(user.id, user.username, user.first_name)

    # Rate limiting
    if is_rate_limited(user.id):
        await update.message.reply_text(
            "⏳ You're sending messages too quickly. Please wait a moment and try again."
        )
        logger.warning("User %s hit the rate limit", user.id)
        return

    # Show a "typing..." indicator while we contact the AI provider
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)

    history = db.get_recent_history(user.id, limit=config.MAX_HISTORY_MESSAGES)
    history_pairs = [(row["message"], row["response"]) for row in history]

    logger.info("AI request from user %s: %s", user.id, user_message[:200])

    try:
        result = await get_ai_response(user_message, history_pairs)
    except AIRequestError as exc:
        logger.error("AI request failed for user %s: %s", user.id, exc)
        await update.message.reply_text(
            "⚠️ Sorry, I couldn't reach the AI service right now. Please try again in a moment."
        )
        return

    logger.info(
        "AI response for user %s (%d tokens)", user.id, result.total_tokens
    )

    # Persist conversation memory and token usage
    db.save_message(user.id, user_message, result.text)
    db.log_token_usage(user.id, result.prompt_tokens, result.completion_tokens, result.total_tokens)

    # Send the reply, splitting into chunks if it's too long for one message
    for chunk in chunk_text(result.text):
        try:
            await update.message.reply_text(chunk, parse_mode=ParseMode.MARKDOWN)
        except Exception:
            # If Markdown parsing fails on the AI's output, fall back to plain text
            await update.message.reply_text(chunk)


# ---------------------------------------------------------------------------
# Global error handler
# ---------------------------------------------------------------------------


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled exception while processing update: %s", update, exc_info=context.error)

    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "⚠️ Something went wrong on my end. The issue has been logged — please try again."
            )
        except Exception:
            logger.exception("Failed to notify user about the error")
