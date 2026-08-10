# ============================================================
#  app/handlers/referral.py — Referal tizimi handler
# ============================================================
"""
Referal dasturi:
  • Do'stlarni taklif qilish va bepul Pro / Ultimate olish
  • Referallar statistikasi va progress bar
  • Referallar ro'yxati
"""
from __future__ import annotations

import html
from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models.user import User
from app.keyboards.referral_kb import referral_main_kb, referral_list_kb
from app.services.referral_service import get_referral_stats

from app.utils.emojis import (
    E_GIFT,
    E_TROPHY,
    E_MEDAL,
    E_CROWN,
    E_CHECK,
    E_TARGET,
    E_CHART,
    E_USERS,
    E_GREEN,
    E_LINK,
    E_HOURGLASS,
)

router = Router(name="referral")


@router.callback_query(F.data == "referral_menu")
async def show_referral_menu(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Referal dasturi asosiy oynasi."""
    stats = await get_referral_stats(session, db_user.telegram_id)
    total_count = stats["total_count"]
    active_count = stats["active_count"]
    progress_bar = stats["progress_bar"]

    bot_info = await callback.bot.get_me()
    bot_username = bot_info.username or settings.bot_username
    ref_link = f"https://t.me/{bot_username}?start=ref_{db_user.telegram_id}"

    # Mukofot holati matni
    if active_count >= 5:
        reward_info = f"{E_TROPHY} <b>Tabriklaymiz! Siz Ultimate tarifini qo'lga kiritgansiz!</b>"
    elif active_count >= 3:
        left = 5 - active_count
        reward_info = f"{E_CHECK} <b>Pro tarifi faol!</b> Ultimate uchun yana <b>{left} ta</b> do'stingiz hisobini ulashi kerak."
    else:
        left = 3 - active_count
        reward_info = f"{E_TARGET} <b>Pro tarifi</b> olish uchun yana <b>{left} ta</b> do'stingiz hisobini ulashi kerak."

    text = f"""
{E_GIFT} <b>BEPUL PREMIUM / DO'STLARNI TAKLIF QILISH</b>

Do'stlaringizni taklif qiling va botning eng zo'r tariflariga <b>mutlaqo bepul</b> ega bo'ling!

{E_TROPHY} <b>SOVG'ALAR:</b>
├ {E_MEDAL} <b>3 ta faol do'st</b> → <b>2 haftalik PRO tarifi</b> (14 kun)
└ {E_CROWN} <b>5 ta faol do'st</b> → <b>2 haftalik ULTIMATE tarifi</b> (14 kun)

<i>💡 Eslatma: Do'stingiz botga kirib o'z Telegram hisobini ulaganida "Faol do'st" hisoblanadi.</i>

━━━━━━━━━━━━━━━━━━━━
{E_CHART} <b>SIZNING STATISTIKANGIZ:</b>
├ {E_USERS} Jami taklif qilinganlar: <b>{total_count} ta</b>
├ {E_GREEN} Hisobini ulagan faol do'stlar: <b>{active_count} ta</b>
└ {E_TARGET} Progress: <code>[{progress_bar}] {active_count}/5</code>

{reward_info}
━━━━━━━━━━━━━━━━━━━━

{E_LINK} <b>Sizning shaxsiy taklif havolangiz:</b>
<code>{ref_link}</code>

<i>Do'stlaringizga yuborish uchun pastdagi tugmani bosing 👇</i>
"""
    await callback.message.edit_text(
        text,
        reply_markup=referral_main_kb(bot_username, db_user.telegram_id),
    )
    await callback.answer()


@router.callback_query(F.data == "my_referrals_list")
async def show_referrals_list(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Foydalanuvchining taklif qilgan odamlari ro'yxati."""
    stats = await get_referral_stats(session, db_user.telegram_id)
    ref_users = stats["ref_users"]

    if not ref_users:
        list_text = "<i>Hozircha hech kim sizning havolangiz orqali kirmagan.</i>"
    else:
        items = []
        for i, u in enumerate(ref_users, 1):
            has_acc = len(u.sessions) > 0 if hasattr(u, "sessions") and u.sessions else False
            status_icon = f"{E_GREEN} Hisob ulangan" if has_acc else f"{E_HOURGLASS} Hisob ulamagan"
            uname = f"@{u.username}" if u.username else "username yo'q"
            safe_name = html.escape(u.full_name or "Foydalanuvchi")
            items.append(f"{i}. <b>{safe_name}</b> ({uname}) — {status_icon}")
        list_text = "\n".join(items)

    text = f"""
{E_USERS} <b>Siz taklif qilgan referallar:</b>

{list_text}

<i>Jami taklif qilinganlar: {stats['total_count']} ta ({stats['active_count']} ta faol)</i>
"""
    await callback.message.edit_text(
        text,
        reply_markup=referral_list_kb(),
    )
    await callback.answer()
