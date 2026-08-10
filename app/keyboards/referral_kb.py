# ============================================================
#  app/keyboards/referral_kb.py — Referal tizimi tugmalari
# ============================================================
from __future__ import annotations

import urllib.parse
from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


from app.utils.emojis import (
    ID_ROCKET,
    ID_USERS,
    ID_HOME,
    ID_GIFT,
)


def referral_main_kb(bot_username: str, user_tg_id: int) -> InlineKeyboardMarkup:
    """Referal bosh sahifasi tugmalari."""
    builder = InlineKeyboardBuilder()

    ref_link = f"https://t.me/{bot_username}?start=ref_{user_tg_id}"
    share_text = (
        "🚀 Telegram'da guruhlarda tezkor metka (tag) qilish, chiroyli profil soati va "
        "avtomatik bio o'rnatish uchun eng zo'r bot!\n\n"
        "👇 Havola orqali kiring:"
    )
    encoded_share = urllib.parse.quote(share_text)
    share_url = f"https://t.me/share/url?url={urllib.parse.quote(ref_link)}&text={encoded_share}"

    builder.button(text="Do'stlarga ulashish (Share)", url=share_url, icon_custom_emoji_id=ID_ROCKET)
    builder.button(text="Referallarim ro'yxati", callback_data="my_referrals_list", icon_custom_emoji_id=ID_USERS)
    builder.button(text="Bosh menyu", callback_data="back_main", icon_custom_emoji_id=ID_HOME)

    builder.adjust(1, 1, 1)
    return builder.as_markup()


def referral_list_kb() -> InlineKeyboardMarkup:
    """Referallar ro'yxati tugmalari."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Referal menyusiga qaytish", callback_data="referral_menu", icon_custom_emoji_id=ID_GIFT)
    return builder.as_markup()
