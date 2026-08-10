# ============================================================
#  app/tasks/cleanup.py — Tag xabarlarni avtomatik o'chirish
# ============================================================
"""
TaggedMessage jadvalidagi xabarlarni 10 daqiqadan keyin
guruhdan o'chirib yuboradi (auto-cleanup).
"""
from __future__ import annotations

from datetime import datetime, timezone

from loguru import logger
from sqlalchemy import select, update

from app.db.session import async_session_factory
from app.db.models.tagged_message import TaggedMessage
from app.db.models.tag_job import TagJob
from app.db.models.user_session import UserSession
from app.userbot.client_manager import get_client


async def cleanup_tagged_messages() -> None:
    """O'chirilishi kerak bo'lgan tag xabarlarni tozalaydi."""
    async with async_session_factory() as session:
        now = datetime.now(timezone.utc)

        # Vaqti kelgan, hali o'chirilmagan xabarlarni topish
        stmt = (
            select(TaggedMessage)
            .where(
                TaggedMessage.is_deleted == False,
                TaggedMessage.delete_after <= now,
            )
            .limit(100)  # Bir safarda ko'pi bilan 100 ta
        )
        result = await session.execute(stmt)
        messages = result.scalars().all()

        if not messages:
            return

        logger.info(f"🧹 {len(messages)} ta tag xabar o'chirilmoqda...")

        # Har bir xabar uchun guruhdan o'chirish
        deleted = 0
        for msg in messages:
            try:
                # TagJob orqali session_id topish
                job = await session.get(TagJob, msg.tag_job_id)
                if not job or not job.session_id:
                    continue

                user_session = await session.get(UserSession, job.session_id)
                if not user_session:
                    continue

                client = await get_client(user_session.id, user_session.session_string)
                if not client:
                    continue

                await client.delete_messages(msg.chat_id, msg.message_id)
                msg.is_deleted = True
                msg.deleted_at = now
                deleted += 1

            except Exception as e:
                logger.debug(f"Xabar o'chirish xatoligi (msg_id={msg.message_id}): {e}")
                # Xabarni o'chirilgan deb belgilash (qayta urinmaslik uchun)
                msg.is_deleted = True

        await session.commit()
        if deleted > 0:
            logger.success(f"✅ {deleted} ta tag xabar tozalandi")
