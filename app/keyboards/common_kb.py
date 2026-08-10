# ============================================================
#  app/keyboards/common_kb.py — Umumiy tugmalar
# ============================================================
"""Ortga qaytish, bekor qilish, tasdiqlash tugmalari."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from app.utils.emojis import ID_HOME, ID_CROSS, ID_CHECK


def back_button(callback_data: str = "back_main") -> InlineKeyboardButton:
    """Ortga tugmasi."""
    return InlineKeyboardButton(text="Ortga", callback_data=callback_data, icon_custom_emoji_id=ID_HOME)


def cancel_kb() -> InlineKeyboardMarkup:
    """Bekor qilish tugmasi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Bekor qilish", callback_data="cancel", icon_custom_emoji_id=ID_CROSS)
    return builder.as_markup()


def confirm_kb(yes_cb: str = "confirm_yes", no_cb: str = "confirm_no") -> InlineKeyboardMarkup:
    """Tasdiqlash tugmalari."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Ha, roziman", callback_data=yes_cb, icon_custom_emoji_id=ID_CHECK)
    builder.button(text="Yo'q, bekor", callback_data=no_cb, icon_custom_emoji_id=ID_CROSS)
    builder.adjust(2)
    return builder.as_markup()


def back_kb(callback_data: str = "back_main") -> InlineKeyboardMarkup:
    """Faqat ortga tugmasi."""
    builder = InlineKeyboardBuilder()
    builder.add(back_button(callback_data))
    return builder.as_markup()
