# ============================================================
#  app/services/referral_service.py — Referal tizimi xizmati
# ============================================================
"""
Referal tizimi:
  • 3 ta hisobini ulagan do'st uchun → 2 haftalik Pro tarifi (14 kun)
  • 5 ta hisobini ulagan do'st uchun → 2 haftalik Ultimate tarifi (14 kun)
"""
from __future__ import annotations

from typing import Dict, Any, List
from aiogram import Bot
from loguru import logger
from sqlalchemy import select, func, distinct
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.db.models.user_session import UserSession, SessionStatus
from app.db.models.subscription import SubscriptionPlan
from app.services.subscription_service import create_subscription


async def get_referral_stats(session: AsyncSession, user_tg_id: int) -> Dict[str, Any]:
    """Foydalanuvchining referal statistikasini hisoblaydi."""
    # 1. Jami taklif qilinganlar
    total_stmt = select(func.count(User.id)).where(User.referred_by == user_tg_id)
    total_res = await session.execute(total_stmt)
    total_count = total_res.scalar() or 0

    # 2. Hisobini ulagan faol referallar
    active_stmt = (
        select(func.count(distinct(User.id)))
        .join(UserSession, User.id == UserSession.user_id)
        .where(
            User.referred_by == user_tg_id,
            UserSession.status == SessionStatus.ACTIVE,
        )
    )
    active_res = await session.execute(active_stmt)
    active_count = active_res.scalar() or 0

    # 3. Referallar ro'yxati (oxirgi 10 ta)
    users_stmt = (
        select(User)
        .where(User.referred_by == user_tg_id)
        .order_by(User.id.desc())
        .limit(10)
    )
    users_res = await session.execute(users_stmt)
    ref_users = users_res.scalars().all()

    # Progress bar yaratish (5 gacha)
    filled = min(active_count, 5)
    progress_bar = "█" * (filled * 2) + "░" * ((5 - filled) * 2)

    return {
        "total_count": total_count,
        "active_count": active_count,
        "ref_users": ref_users,
        "progress_bar": progress_bar,
    }


async def check_and_reward_referral(
    bot: Bot, session: AsyncSession, inviter_tg_id: int
) -> None:
    """
    Yangi referal hisob ulaganida taklif qiluvchiga mukofot berishni tekshiradi.
    """
    if not inviter_tg_id:
        return

    # Taklif qiluvchi foydalanuvchini topish
    stmt = select(User).where(User.telegram_id == inviter_tg_id)
    res = await session.execute(stmt)
    inviter = res.scalar_one_or_none()
    if not inviter:
        return

    # Faol referallar soni
    active_stmt = (
        select(func.count(distinct(User.id)))
        .join(UserSession, User.id == UserSession.user_id)
        .where(
            User.referred_by == inviter_tg_id,
            UserSession.status == SessionStatus.ACTIVE,
        )
    )
    active_res = await session.execute(active_stmt)
    active_count = active_res.scalar() or 0

    logger.info(f"Referal tekshiruvi: inviter={inviter_tg_id}, faol referallar={active_count}")

    # 3 ta referal -> 2 haftalik Pro tarifi
    if active_count == 3:
        try:
            await create_subscription(
                session=session,
                user_id=inviter.id,
                plan=SubscriptionPlan.PRO,
                days=14,
                granted_by=0,  # Tizim tomonidan
            )
            await session.flush()

            msg = (
                "🎉 <b>TABRIKLAYMIZ!</b>\n\n"
                "Siz taklif qilgan <b>3 ta do'stingiz</b> o'z hisobini botga muvaffaqiyatli uladi!\n\n"
                "🎁 Sizga <b>2 haftalik PRO tarifi</b> bepul sovg'a qilindi! 🚀\n\n"
                "⭐ Endi 7 talik metka, chiroyli shriftlar va barcha imkoniyatlardan foydalanishingiz mumkin!"
            )
            await bot.send_message(chat_id=inviter_tg_id, text=msg)
            logger.success(f"🎁 Inviter {inviter_tg_id} ga 2 haftalik Pro tarifi berildi!")
        except Exception as e:
            logger.error(f"Referal Pro mukofot xatoligi: {e}")

    # 5 ta referal -> 2 haftalik Ultimate tarifi
    elif active_count == 5:
        try:
            await create_subscription(
                session=session,
                user_id=inviter.id,
                plan=SubscriptionPlan.ULTIMATE,
                days=14,
                granted_by=0,  # Tizim tomonidan
            )
            await session.flush()

            msg = (
                "👑 <b>MAXSUS TABRIK!</b>\n\n"
                "Siz taklif qilgan <b>5 ta do'stingiz</b> o'z hisobini botga muvaffaqiyatli uladi!\n\n"
                "🏆 Sizga eng yuqori <b>2 haftalik ULTIMATE tarifi</b> bepul sovg'a qilindi! 👑\n\n"
                "⚡ Endi 10 talik ultra tez metka, barcha 15 ta premium shrift va eng yuqori tezlikdan cheklovsiz foydalaning!"
            )
            await bot.send_message(chat_id=inviter_tg_id, text=msg)
            logger.success(f"👑 Inviter {inviter_tg_id} ga 2 haftalik Ultimate tarifi berildi!")
        except Exception as e:
            logger.error(f"Referal Ultimate mukofot xatoligi: {e}")
