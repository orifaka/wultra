# ============================================================
#  app/tasks/clock_updater.py — Profil soati har daqiqalik yangilash
# ============================================================
"""
Har daqiqada barcha faol profil soatlarini yangilaydi.
Familiya yoniga Asia/Tashkent vaqtini qo'shadi.
"""
from __future__ import annotations

from loguru import logger
from sqlalchemy import select

from app.db.session import async_session_factory
from app.db.models.profile_clock import ProfileClock
from app.db.models.user_session import UserSession
from app.userbot.client_manager import get_client
from app.userbot.profile_manager import update_clock_in_name


async def update_all_clocks() -> None:
    """Barcha faol profil soatlarini yangilaydi."""
    async with async_session_factory() as session:
        stmt = select(ProfileClock).where(ProfileClock.is_enabled == True)
        result = await session.execute(stmt)
        clocks = result.scalars().all()

        if not clocks:
            return

        updated = 0
        for clock in clocks:
            try:
                user_session = await session.get(UserSession, clock.session_id)
                if not user_session:
                    continue

                client = await get_client(user_session.id, user_session.session_string)
                if not client:
                    continue

                success = await update_clock_in_name(
                    client=client,
                    original_last_name=clock.original_last_name or "",
                    font_style=clock.font_style,
                    separator=clock.separator,
                )
                if success:
                    updated += 1

            except Exception as e:
                logger.debug(f"Soat yangilash xatoligi (clock_id={clock.id}): {e}")

        if updated > 0:
            logger.debug(f"🕐 {updated} ta profil soati yangilandi")
