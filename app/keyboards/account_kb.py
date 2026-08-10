# ============================================================
#  app/keyboards/account_kb.py — Hisob boshqaruvi tugmalari
# ============================================================
"""Hisob ulash, tahrirlash, o'chirish tugmalari."""
from __future__ import annotations

from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.keyboards.common_kb import back_button


from app.utils.emojis import (
    ID_GREEN,
    ID_RED,
    ID_LINK,
    ID_REFRESH,
    ID_TRASH,
    ID_CHECK,
    ID_CROSS,
)


def account_list_kb(sessions: list) -> object:
    """
    Ulangan hisoblar ro'yxati.
    
    Har bir hisob uchun tugma (ism + status emoji).
    """
    builder = InlineKeyboardBuilder()

    for s in sessions:
        icon_id = ID_GREEN if s.status.value == "active" else ID_RED
        name = s.account_first_name or s.phone_number
        builder.button(
            text=name,
            callback_data=f"account:{s.id}",
            icon_custom_emoji_id=icon_id,
        )

    builder.button(text="Yangi hisob ulash", callback_data="link_account", icon_custom_emoji_id=ID_LINK)
    builder.add(back_button())
    builder.adjust(1)
    return builder.as_markup()


def account_detail_kb(session_id: int) -> object:
    """Hisob tafsilotlari — tahrirlash, o'chirish, status."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Statusni yangilash", callback_data=f"acc_refresh:{session_id}", icon_custom_emoji_id=ID_REFRESH)
    builder.button(text="Hisobni o'chirish", callback_data=f"acc_delete:{session_id}", icon_custom_emoji_id=ID_TRASH)
    builder.add(back_button("my_accounts"))
    builder.adjust(2, 1)
    return builder.as_markup()


def account_delete_confirm_kb(session_id: int) -> object:
    """Hisobni o'chirish tasdiqlash."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Ha, o'chirish", callback_data=f"acc_delete_yes:{session_id}", icon_custom_emoji_id=ID_CHECK)
    builder.button(text="Yo'q", callback_data=f"account:{session_id}", icon_custom_emoji_id=ID_CROSS)
    builder.adjust(2)
    return builder.as_markup()


from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove


def phone_request_reply_kb() -> ReplyKeyboardMarkup:
    """Telefon raqamni ulashish yoki qo'lda kiritish reply klaviaturasi."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Telefon raqamni ulashish", request_contact=True)],
            [KeyboardButton(text="❌ Bekor qilish")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def phone_request_kb() -> object:
    """Telefon raqam kiritish ko'rsatmasi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="❌ Bekor qilish", callback_data="cancel")
    return builder.as_markup()


def code_input_kb() -> object:
    """Kodni kiritish uchun raqamli tugmalar (xavfsizlik uchun)."""
    builder = InlineKeyboardBuilder()
    # Raqamli tugmalar 3x3 + 0
    for i in range(1, 10):
        builder.button(text=str(i), callback_data=f"code_digit:{i}")
    builder.button(text="⬅️", callback_data="code_digit:backspace")
    builder.button(text="0", callback_data="code_digit:0")
    builder.button(text="✅", callback_data="code_digit:submit")
    builder.button(text="❌ Bekor qilish", callback_data="cancel")
    builder.adjust(3, 3, 3, 3, 1)
    return builder.as_markup()
