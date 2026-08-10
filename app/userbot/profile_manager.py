# ============================================================
#  app/userbot/profile_manager.py — Profil boshqaruvi
# ============================================================
"""
Foydalanuvchi profilini MTProto orqali boshqarish:
  • Bio reklama qo'yish/olib tashlash
  • Profil soatini yangilash (familiyaga vaqt qo'shish)
"""
from __future__ import annotations

from loguru import logger
from pyrogram import Client
from pyrogram.errors import FloodWait
from pyrogram.raw.functions.account import UpdateProfile

from app.utils.helpers import format_time_hm
from app.utils.unicode_fonts import convert_time
from app.db.models.profile_clock import ClockFontStyle


async def set_bio(client: Client, new_bio: str) -> bool:
    """Foydalanuvchi bio (About) qismini o'zgartiradi."""
    try:
        await client.invoke(UpdateProfile(about=new_bio))
        return True
    except FloodWait as e:
        logger.warning(f"Bio yangilashda FloodWait: {e.value}s")
        return False
    except Exception as e:
        logger.error(f"Bio yangilash xatoligi: {e}")
        return False


async def get_current_bio(client: Client) -> str:
    """Foydalanuvchining joriy bio matnini oladi."""
    try:
        chat = await client.get_chat("me")
        return chat.bio or ""
    except Exception as e:
        logger.error(f"Bio olish xatoligi: {e}")
        return ""


async def get_current_name(client: Client) -> tuple[str, str]:
    """Foydalanuvchining joriy ism va familiyasini oladi."""
    try:
        me = await client.get_me()
        return me.first_name or "", me.last_name or ""
    except Exception as e:
        logger.error(f"Ism olish xatoligi: {e}")
        return "", ""


async def update_last_name(client: Client, last_name: str) -> bool:
    """Familiyani yangilaydi (soat qo'shish uchun)."""
    try:
        await client.invoke(UpdateProfile(last_name=last_name))
        return True
    except FloodWait as e:
        logger.warning(f"Familiya yangilashda FloodWait: {e.value}s")
        return False
    except Exception as e:
        logger.error(f"Familiya yangilash xatoligi: {e}")
        return False


async def update_clock_in_name(
    client: Client,
    original_last_name: str,
    font_style: ClockFontStyle,
    separator: str = " | ",
) -> bool:
    """
    Familiya yoniga vaqtni qo'shadi:
    "Aliyev | 𝟏𝟒:𝟑𝟎"
    """
    time_str = format_time_hm()
    styled_time = convert_time(time_str, font_style)
    new_last_name = f"{original_last_name}{separator}{styled_time}"

    # Telegram familiya limiti 64 belgi
    if len(new_last_name) > 64:
        new_last_name = new_last_name[:64]

    return await update_last_name(client, new_last_name)


async def set_ad_bio(client: Client, bot_username: str, days_left: int = 7) -> bool:
    """Bio'ga reklama matnini yozadi."""
    ad_text = f"⚡️ Tag & Profil Soati: @{bot_username}"
    if len(ad_text) > 70:
        ad_text = f"@{bot_username}"
    return await set_bio(client, ad_text)


async def restore_bio(client: Client, original_bio: str) -> bool:
    """Asl bio matnini qaytaradi."""
    return await set_bio(client, original_bio or "")


async def restore_last_name(client: Client, original_last_name: str) -> bool:
    """Asl familiyani qaytaradi."""
    return await update_last_name(client, original_last_name or "")
