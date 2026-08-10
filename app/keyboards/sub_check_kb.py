# ============================================================
#  app/keyboards/sub_check_kb.py — Majburiy obuna tugmalari
# ============================================================
"""Foydalanuvchini kanalga a'zo bo'lish va tekshirish tugmalari."""
from __future__ import annotations

from typing import List
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.db.models.required_channel import RequiredChannel
from app.utils.emojis import ID_LINK, ID_CHECK


def force_sub_kb(unsubscribed_channels: List[RequiredChannel]) -> object:
    """Majburiy kanallarga havola va tekshirish tugmasi."""
    builder = InlineKeyboardBuilder()

    for ch in unsubscribed_channels:
        builder.button(
            text=f"{ch.title}",
            url=ch.invite_link,
            icon_custom_emoji_id=ID_LINK,
        )

    builder.button(
        text="Obunani tekshirish",
        callback_data="check_subscription",
        icon_custom_emoji_id=ID_CHECK,
    )
    builder.adjust(1)
    return builder.as_markup()
