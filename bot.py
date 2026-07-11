"""
bot.py
------
Application entry point. Wires up configuration, the database, logging,
and all Telegram handlers, then starts polling for updates.

Run with:  python bot.py
"""

from telegram import Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

import config
import database as db
import handlers
from utils import logger


def build_application() -> Application:
    """Construct and configure the python-telegram-bot Application."""
    application = Application.builder().token(config.BOT_TOKEN).build()

    # --- Commands ---
    application.add_handler(CommandHandler("start", handlers.start_command))
    application.add_handler(CommandHandler("help", handlers.help_command))
    application.add_handler(CommandHandler("about", handlers.about_command))
    application.add_handler(CommandHandler("reset", handlers.reset_command))
    application.add_handler(CommandHandler("stats", handlers.stats_command))
    application.add_handler(CommandHandler("adminstats", handlers.admin_stats_command))

    # --- Callback queries (inline keyboard buttons) ---
    application.add_handler(
        CallbackQueryHandler(handlers.reset_callback, pattern="^(confirm_reset|cancel_reset)$")
    )
    application.add_handler(
        CallbackQueryHandler(
            handlers.menu_callback, pattern="^(menu_help|menu_about|menu_reset|menu_stats)$"
        )
    )

    # --- Plain text messages -> AI chat ---
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.handle_message))

    # --- Global error handler ---
    application.add_error_handler(handlers.error_handler)

    return application


def main() -> None:
    logger.info("=" * 60)
    logger.info("Starting Telegram AI Bot...")

    try:
        config.validate_config()
    except EnvironmentError as exc:
        logger.critical(str(exc))
        raise SystemExit(1) from exc

    db.init_db()

    application = build_application()

    logger.info("Bot is up and polling for updates.")
    application.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()
