# ============================================================
#  app/keyboards/tag_settings_kb.py — Metka sozlamalari tugmalari
# ============================================================
from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


from app.utils.emojis import (
    ID_NUMBERS,
    ID_ART,
    ID_MEMO,
    ID_HOME,
    ID_PEN,
    ID_REFRESH,
    ID_TRASH,
    ID_TAG,
    ID_GEAR,
)


def tag_settings_main_kb(batch_size: int = 5, tag_mode: str = "standard", words_count: int = 0) -> InlineKeyboardMarkup:
    """Metka sozlamalari bosh menyusi tugmalari."""
    builder = InlineKeyboardBuilder()

    mode_label = "Turli so'zlar" if tag_mode == "words" else "Oddiy"
    builder.button(text=f"Metka soni: {batch_size} talik", callback_data="tag_set_batch", icon_custom_emoji_id=ID_NUMBERS)
    builder.button(text=f"Uslub: {mode_label}", callback_data="tag_toggle_mode", icon_custom_emoji_id=ID_ART)
    builder.button(text=f"So'zlar bazasi ({words_count} ta)", callback_data="tag_words_list", icon_custom_emoji_id=ID_MEMO)
    builder.button(text="Sozlamalar", callback_data="settings", icon_custom_emoji_id=ID_GEAR)

    builder.adjust(1, 1, 1, 1)
    return builder.as_markup()


def tag_batch_kb(current_batch: int = 5) -> InlineKeyboardMarkup:
    """Metka sonini tanlash inline tugmalari."""
    builder = InlineKeyboardBuilder()

    options = [1, 2, 3, 5, 10]
    for opt in options:
        check = " (Faol)" if opt == current_batch else ""
        builder.button(text=f"{opt} talik metka{check}", callback_data=f"tag_batch:{opt}", icon_custom_emoji_id=ID_NUMBERS)

    builder.button(text="Ortga", callback_data="tag_settings", icon_custom_emoji_id=ID_TAG)
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup()


def tag_words_kb() -> InlineKeyboardMarkup:
    """So'zlar ro'yxatini boshqarish tugmalari."""
    builder = InlineKeyboardBuilder()

    builder.button(text="Yangi so'zlar qo'shish", callback_data="tag_add_words", icon_custom_emoji_id=ID_PEN)
    builder.button(text="Standart so'zlarni tiklash", callback_data="tag_reset_words", icon_custom_emoji_id=ID_REFRESH)
    builder.button(text="Barcha so'zlarni tozalash", callback_data="tag_clear_words", icon_custom_emoji_id=ID_TRASH)
    builder.button(text="Ortga", callback_data="tag_settings", icon_custom_emoji_id=ID_TAG)

    builder.adjust(1, 1, 1, 1)
    return builder.as_markup()
