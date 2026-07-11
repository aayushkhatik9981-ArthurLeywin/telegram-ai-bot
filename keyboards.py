"""
keyboards.py
------------
Inline keyboard layouts used by the bot's command responses.
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Keyboard shown after /start with quick access to common actions."""
    buttons = [
        [
            InlineKeyboardButton("ℹ️ Help", callback_data="menu_help"),
            InlineKeyboardButton("📖 About", callback_data="menu_about"),
        ],
        [
            InlineKeyboardButton("🔄 Reset Conversation", callback_data="menu_reset"),
            InlineKeyboardButton("📊 My Stats", callback_data="menu_stats"),
        ],
    ]
    return InlineKeyboardMarkup(buttons)


def confirm_reset_keyboard() -> InlineKeyboardMarkup:
    """Confirmation keyboard before wiping a user's conversation history."""
    buttons = [
        [
            InlineKeyboardButton("✅ Yes, reset", callback_data="confirm_reset"),
            InlineKeyboardButton("❌ Cancel", callback_data="cancel_reset"),
        ]
    ]
    return InlineKeyboardMarkup(buttons)
