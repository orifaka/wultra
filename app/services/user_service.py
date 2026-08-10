# ============================================================
#  app/services/user_service.py — Foydalanuvchi CRUD
# ============================================================
"""User va UserSession bilan bog'liq barcha CRUD operatsiyalar."""
from __future__ import annotations

from typing import Optional, Sequence

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.user import User
from app.db.models.user_session import UserSession, SessionStatus
from app.db.models.subscription import Subscription, SubscriptionPlan


async def get_user_by_tg_id(session: AsyncSession, telegram_id: int) -> Optional[User]:
    """Telegram ID orqali foydalanuvchini topadi."""
    stmt = (
        select(User)
        .options(
            selectinload(User.sessions),
            selectinload(User.subscriptions),
            selectinload(User.profile_clock),
        )
        .where(User.telegram_id == telegram_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_user_by_username(session: AsyncSession, username: str) -> Optional[User]:
    """Username orqali foydalanuvchini topadi."""
    clean = username.lstrip("@").lower()
    stmt = (
        select(User)
        .options(selectinload(User.sessions), selectinload(User.subscriptions))
        .where(func.lower(User.username) == clean)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_active_sessions(session: AsyncSession, user_id: int) -> Sequence[UserSession]:
    """Foydalanuvchining faol sessiyalarini qaytaradi."""
    stmt = (
        select(UserSession)
        .where(
            UserSession.user_id == user_id,
            UserSession.status == SessionStatus.ACTIVE,
        )
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_all_sessions(session: AsyncSession, user_id: int) -> Sequence[UserSession]:
    """Foydalanuvchining barcha sessiyalarini qaytaradi."""
    stmt = select(UserSession).where(UserSession.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_session_by_id(session: AsyncSession, session_id: int) -> Optional[UserSession]:
    """Sessiyani ID orqali topadi."""
    return await session.get(UserSession, session_id)


async def get_active_user_count(session: AsyncSession) -> int:
    """Faol foydalanuvchilar sonini qaytaradi."""
    stmt = select(func.count()).select_from(User).where(User.is_active == True)
    result = await session.execute(stmt)
    return result.scalar() or 0


async def get_total_user_count(session: AsyncSession) -> int:
    """Jami foydalanuvchilar sonini qaytaradi."""
    stmt = select(func.count()).select_from(User)
    result = await session.execute(stmt)
    return result.scalar() or 0


async def get_active_session_count(session: AsyncSession) -> int:
    """Faol MTProto sessiyalar sonini qaytaradi."""
    stmt = (
        select(func.count())
        .select_from(UserSession)
        .where(UserSession.status == SessionStatus.ACTIVE)
    )
    result = await session.execute(stmt)
    return result.scalar() or 0


async def get_all_active_user_ids(session: AsyncSession) -> Sequence[int]:
    """Barcha faol foydalanuvchilarning Telegram ID'larini qaytaradi (broadcast uchun)."""
    stmt = select(User.telegram_id).where(User.is_active == True)
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_user_active_plan(session: AsyncSession, user_id: int) -> str:
    """Foydalanuvchining joriy faol tarifini qaytaradi."""
    stmt = (
        select(Subscription.plan)
        .where(
            Subscription.user_id == user_id,
            Subscription.is_active == True,
        )
        .order_by(Subscription.created_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    plan = result.scalar_one_or_none()
    return plan.value if plan else "basic"
