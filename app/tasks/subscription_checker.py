# ============================================================
#  app/tasks/subscription_checker.py — Obuna muddat tekshiruvi
# ============================================================
"""Har soatda muddati o'tgan obunalarni deaktivatsiya qiladi."""
from __future__ import annotations

from loguru import logger

from app.db.session import async_session_factory
from app.services.subscription_service import check_and_expire_subscriptions


async def check_expired_subscriptions() -> None:
    """Muddati o'tgan obunalarni o'chiradi."""
    async with async_session_factory() as session:
        count = await check_and_expire_subscriptions(session)
        await session.commit()
        if count > 0:
            logger.info(f"⭐ {count} ta obuna muddati tugadi va deaktivatsiya qilindi")
