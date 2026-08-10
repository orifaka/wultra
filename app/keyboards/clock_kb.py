# ============================================================
#  app/keyboards/clock_kb.py — Profil soati shrift tugmalari
# ============================================================
"""Profil soati yoqish, shrift tanlash, paginatsiya va sozlamalar."""
from __future__ import annotations

import math
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.keyboards.common_kb import back_button
from app.utils.unicode_fonts import get_all_font_previews
from app.utils.emojis import (
    ID_STOP,
    ID_ART,
    ID_CLOCK,
    ID_CHECK,
    ID_CROSS,
)


def clock_menu_kb(is_enabled: bool = False) -> object:
    """Profil soati asosiy menyu."""
    builder = InlineKeyboardBuilder()
    if is_enabled:
        builder.button(text="Soatni o'chirish", callback_data="clock_disable", icon_custom_emoji_id=ID_STOP)
        builder.button(text="Shriftni o'zgartirish", callback_data="clock_fonts", icon_custom_emoji_id=ID_ART)
    else:
        builder.button(text="Soatni yoqish", callback_data="clock_enable", icon_custom_emoji_id=ID_CLOCK)
    builder.add(back_button())
    builder.adjust(1)
    return builder.as_markup()


def clock_disclaimer_kb() -> object:
    """Ogohlantirish — Telegram limitlari haqida."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Tushundim, davom etish", callback_data="clock_accept_disclaimer", icon_custom_emoji_id=ID_CHECK)
    builder.button(text="Bekor qilish", callback_data="profile_clock", icon_custom_emoji_id=ID_CROSS)
    builder.adjust(1)
    return builder.as_markup()


def clock_fonts_kb(is_ultimate: bool = False, page: int = 1, per_page: int = 6) -> object:
    """
    Shrift tanlash menyusi (paginatsiyalangan).
    
    Har bir tugmada shrift preview ko'rsatiladi: "𝟏𝟐:𝟑𝟒 (Bold)"
    """
    builder = InlineKeyboardBuilder()
    
    all_previews = get_all_font_previews(is_ultimate=is_ultimate)
    total_fonts = len(all_previews)
    total_pages = max(1, math.ceil(total_fonts / per_page))
    page = max(1, min(page, total_pages))

    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    page_items = all_previews[start_idx:end_idx]

    # Shrift tugmalari
    for style, preview_text in page_items:
        builder.button(
            text=preview_text,
            callback_data=f"clock_font:{style.value}",
        )
    builder.adjust(1)

    # Paginatsiya tugmalari
    if total_pages > 1:
        nav_builder = InlineKeyboardBuilder()
        if page > 1:
            nav_builder.button(text="◀️ Oldingi", callback_data=f"clock_fonts_page:{page - 1}")
        nav_builder.button(text=f"📄 {page}/{total_pages}", callback_data="clock_noop")
        if page < total_pages:
            nav_builder.button(text="Keyingi ▶️", callback_data=f"clock_fonts_page:{page + 1}")
        nav_builder.adjust(3 if (page > 1 and page < total_pages) else 2)
        builder.attach(nav_builder)

    builder.add(back_button("profile_clock"))
    return builder.as_markup()
