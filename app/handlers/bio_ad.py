# ============================================================
#  app/handlers/bio_ad.py — Bio reklama handler
# ============================================================
"""Bio reklama yoqish/o'chirish va holat ko'rsatish."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.db.models.bio_ad import BioAd
from app.db.models.user_session import UserSession
from app.keyboards.common_kb import back_kb, confirm_kb
from app.services.user_service import get_active_sessions, get_user_active_plan
from app.userbot.client_manager import get_client
from app.userbot.profile_manager import get_current_bio, set_ad_bio, restore_bio
from app.config import settings

from app.utils.emojis import (
    E_SPEAKER,
    E_CROSS,
    E_MEMO,
    E_CALENDAR,
    E_TRASH,
    E_WARNING,
    E_CHECK,
    E_REFRESH,
    ID_TRASH,
)

router = Router(name="bio_ad")


@router.callback_query(F.data == "bio_ad_menu")
async def bio_ad_menu(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Bio reklama menyusi."""
    plan = await get_user_active_plan(session, db_user.id)
    if plan == "basic":
        await callback.message.edit_text(
            f"{E_SPEAKER} <b>Bio reklama</b>\n\n"
            f"{E_CROSS} Bu funksiya faqat <b>Pro</b> va <b>Ultimate</b> "
            f"foydalanuvchilar uchun mavjud.",
            reply_markup=back_kb(),
        )
        await callback.answer()
        return

    # Faol reklama bor-yo'qligini tekshirish
    stmt = (
        select(BioAd)
        .where(BioAd.user_id == db_user.id, BioAd.is_active == True)
        .limit(1)
    )
    result = await session.execute(stmt)
    active_ad = result.scalar_one_or_none()

    if active_ad:
        text = (
            f"{E_SPEAKER} <b>Bio reklama — Faol</b>\n\n"
            f"{E_MEMO} Reklama: <i>{active_ad.ad_text}</i>\n"
            f"{E_CALENDAR} Qolgan kun: <b>{active_ad.days_remaining}</b>\n\n"
            f"❓ Reklamani olib tashlamoqchimisiz?"
        )
        from aiogram.utils.keyboard import InlineKeyboardBuilder
        builder = InlineKeyboardBuilder()
        builder.button(text="Reklamani olib tashlash", callback_data="bio_ad_remove", icon_custom_emoji_id=ID_TRASH)
        from app.keyboards.common_kb import back_button
        builder.add(back_button())
        builder.adjust(1)
        await callback.message.edit_text(text, reply_markup=builder.as_markup())
    else:
        text = (
            f"{E_SPEAKER} <b>Bio reklama</b>\n\n"
            f"Bio (About) qismingizga 7 kunlik reklama qo'yiladi:\n"
            f"<i>«@{settings.bot_username} yordamida qo'yildi (qoldi: 7 kun)»</i>\n\n"
            f"{E_WARNING} Asl bio'ingiz saqlanadi va 7 kundan keyin qaytariladi.\n\n"
            f"❓ Yoqmoqchimisiz?"
        )
        await callback.message.edit_text(
            text, reply_markup=confirm_kb("bio_ad_enable", "back_main"),
        )

    await callback.answer()


@router.callback_query(F.data == "bio_ad_enable")
async def bio_ad_enable(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Bio reklamani yoqish."""
    sessions = await get_active_sessions(session, db_user.id)
    if not sessions:
        await callback.answer("❌ Avval hisob ulang!", show_alert=True)
        return

    user_session = sessions[0]
    client = await get_client(user_session.id, user_session.session_string)
    if not client:
        await callback.answer("❌ Sessiya bilan bog'lanib bo'lmadi", show_alert=True)
        return

    # Asl bio olish
    original_bio = await get_current_bio(client)

    # Reklama qo'yish
    now = datetime.now(timezone.utc)
    success = await set_ad_bio(client, settings.bot_username, 7)

    if not success:
        await callback.answer("❌ Bio yangilashda xatolik", show_alert=True)
        return

    # Bazaga saqlash
    ad = BioAd(
        user_id=db_user.id,
        session_id=user_session.id,
        original_bio=original_bio,
        ad_text=f"@{settings.bot_username} yordamida qo'yildi (qoldi: 7 kun)",
        days_remaining=7,
        started_at=now,
        expires_at=now + timedelta(days=7),
        is_active=True,
    )
    session.add(ad)
    await session.flush()

    await callback.message.edit_text(
        f"{E_CHECK} <b>Bio reklama yoqildi!</b>\n\n"
        f"{E_MEMO} Bio: <i>@{settings.bot_username} yordamida qo'yildi (qoldi: 7 kun)</i>\n"
        f"{E_CALENDAR} Muddat: 7 kun\n"
        f"{E_REFRESH} Har kuni avtomatik yangilanadi\n\n"
        f"7 kundan keyin asl bio'ingiz qaytariladi.",
        reply_markup=back_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "bio_ad_remove")
async def bio_ad_remove(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Bio reklamani olib tashlash."""
    stmt = (
        select(BioAd)
        .where(BioAd.user_id == db_user.id, BioAd.is_active == True)
    )
    result = await session.execute(stmt)
    active_ad = result.scalar_one_or_none()

    if not active_ad:
        await callback.answer("Faol reklama yo'q", show_alert=True)
        return

    # Asl bio qaytarish
    if active_ad.session_id:
        user_session = await session.get(UserSession, active_ad.session_id)
        if user_session:
            client = await get_client(user_session.id, user_session.session_string)
            if client:
                await restore_bio(client, active_ad.original_bio or "")

    active_ad.is_active = False
    active_ad.is_restored = True
    await session.flush()

    await callback.message.edit_text(
        f"{E_CHECK} <b>Bio reklama olib tashlandi!</b>\n\n"
        f"Asl bio'ingiz qaytarildi.",
        reply_markup=back_kb(),
    )
    await callback.answer()
