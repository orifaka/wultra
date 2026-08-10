# ============================================================
#  app/tasks/bio_timer.py — Bio reklama kunlik taymer
# ============================================================
"""
Har kuni bio reklamadagi qolgan kunlarni kamaytiradi.
7 kundan keyin asl bio qaytariladi.
"""
from __future__ import annotations

from datetime import datetime, timezone

from loguru import logger
from sqlalchemy import select

from app.db.session import async_session_factory
from app.db.models.bio_ad import BioAd
from app.db.models.user_session import UserSession
from app.userbot.client_manager import get_client
from app.userbot.profile_manager import set_ad_bio, restore_bio
from app.config import settings


async def process_bio_ads() -> None:
    """Barcha faol bio reklamalarni yangilaydi yoki olib tashlaydi."""
    async with async_session_factory() as session:
        stmt = select(BioAd).where(BioAd.is_active == True)
        result = await session.execute(stmt)
        ads = result.scalars().all()

        if not ads:
            return

        logger.info(f"📣 {len(ads)} ta bio reklama qayta ishlanmoqda...")

        for ad in ads:
            try:
                user_session = await session.get(UserSession, ad.session_id)
                if not user_session:
                    continue

                client = await get_client(user_session.id, user_session.session_string)
                if not client:
                    continue

                ad.days_remaining -= 1

                if ad.days_remaining <= 0:
                    # Muddat tugadi — asl bio qaytarish
                    success = await restore_bio(client, ad.original_bio or "")
                    ad.is_active = False
                    ad.is_restored = success
                    logger.info(f"📣 Bio reklama olib tashlandi (user_id={ad.user_id})")
                else:
                    # Kunni yangilash
                    await set_ad_bio(client, settings.bot_username, ad.days_remaining)
                    logger.debug(
                        f"📣 Bio yangilandi: user_id={ad.user_id}, "
                        f"qoldi={ad.days_remaining} kun"
                    )

            except Exception as e:
                logger.error(f"Bio reklama xatoligi (ad_id={ad.id}): {e}")

        await session.commit()
