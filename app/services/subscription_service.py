# ============================================================
#  app/services/subscription_service.py — Obuna boshqaruvi
# ============================================================
"""Obuna yaratish, tekshirish, Stars to'lov boshqaruvi."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.subscription import Subscription, SubscriptionPlan


async def create_subscription(
    session: AsyncSession,
    user_id: int,
    plan: SubscriptionPlan,
    days: int = 7,
    stars_paid: int = 0,
    telegram_charge_id: str | None = None,
    invoice_payload: str | None = None,
    granted_by: int | None = None,
) -> Subscription:
    """Yangi obuna yaratadi va eski obunalarni deaktivatsiya qiladi."""
    # Eski faol obunalarni o'chirish
    await session.execute(
        update(Subscription)
        .where(Subscription.user_id == user_id, Subscription.is_active == True)
        .values(is_active=False)
    )

    now = datetime.now(timezone.utc)
    sub = Subscription(
        user_id=user_id,
        plan=plan,
        stars_paid=stars_paid,
        is_active=True,
        expires_at=now + timedelta(days=days) if plan != SubscriptionPlan.BASIC else None,
        telegram_charge_id=telegram_charge_id,
        invoice_payload=invoice_payload,
        granted_by_admin_id=granted_by,
    )
    session.add(sub)
    await session.flush()
    return sub


async def get_active_subscription(
    session: AsyncSession, user_id: int
) -> Optional[Subscription]:
    """Foydalanuvchining joriy faol obunasini qaytaradi."""
    stmt = (
        select(Subscription)
        .where(
            Subscription.user_id == user_id,
            Subscription.is_active == True,
        )
        .order_by(Subscription.created_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def check_and_expire_subscriptions(session: AsyncSession) -> int:
    """Muddati o'tgan obunalarni deaktivatsiya qiladi. Nechta expire bo'lganini qaytaradi."""
    now = datetime.now(timezone.utc)
    stmt = (
        update(Subscription)
        .where(
            Subscription.is_active == True,
            Subscription.expires_at != None,
            Subscription.expires_at < now,
        )
        .values(is_active=False)
    )
    result = await session.execute(stmt)
    return result.rowcount
