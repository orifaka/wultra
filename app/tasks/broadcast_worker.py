# ============================================================
#  app/tasks/broadcast_worker.py — Broadcast xabar yuboruvchi
# ============================================================
"""
Ommaviy xabarlarni FloodWait limitlarini hisobga olib,
asinxron yuboradi.
"""
from __future__ import annotations

import asyncio

from aiogram import Bot
from aiogram.exceptions import (
    TelegramForbiddenError,
    TelegramRetryAfter,
    TelegramBadRequest,
)
from loguru import logger
from sqlalchemy import update

from app.db.session import async_session_factory
from app.db.models.broadcast import Broadcast, BroadcastStatus
from app.db.models.user import User
from app.services.user_service import get_all_active_user_ids


async def send_broadcast(bot: Bot, broadcast_id: int) -> None:
    """
    Broadcast xabarni barcha faol foydalanuvchilarga yuboradi.
    FloodWait limitlarini avtomatik boshqaradi.
    """
    async with async_session_factory() as session:
        broadcast = await session.get(Broadcast, broadcast_id)
        if not broadcast:
            return

        # Statusni yangilash
        broadcast.status = BroadcastStatus.IN_PROGRESS
        from datetime import datetime, timezone
        broadcast.started_at = datetime.now(timezone.utc)

        # Barcha faol userlarni olish
        user_ids = await get_all_active_user_ids(session)
        broadcast.total_users = len(user_ids)
        await session.commit()

        logger.info(f"📢 Broadcast #{broadcast_id} boshlandi: {len(user_ids)} ta user")

        sent = 0
        failed = 0

        for user_id in user_ids:
            try:
                if broadcast.photo_file_id:
                    # Rasmli xabar
                    await bot.send_photo(
                        chat_id=user_id,
                        photo=broadcast.photo_file_id,
                        caption=broadcast.text,
                        reply_markup=_build_inline_kb(broadcast.inline_keyboard_json),
                    )
                else:
                    # Faqat matnli xabar
                    await bot.send_message(
                        chat_id=user_id,
                        text=broadcast.text,
                        reply_markup=_build_inline_kb(broadcast.inline_keyboard_json),
                    )
                sent += 1

            except TelegramRetryAfter as e:
                # FloodWait — kutish
                logger.warning(f"📢 FloodWait: {e.retry_after}s kutish")
                await asyncio.sleep(e.retry_after + 1)
                # Qayta urinish
                try:
                    await bot.send_message(chat_id=user_id, text=broadcast.text)
                    sent += 1
                except Exception:
                    failed += 1

            except TelegramForbiddenError:
                # User botni bloklagan
                failed += 1

            except TelegramBadRequest:
                failed += 1

            except Exception as e:
                logger.debug(f"Broadcast xatolik user={user_id}: {e}")
                failed += 1

            # Telegram limitlari uchun kechikish
            await asyncio.sleep(0.05)  # 20 xabar/soniya

            # Har 50 ta xabardan keyin bazani yangilash
            if (sent + failed) % 50 == 0:
                async with async_session_factory() as update_session:
                    await update_session.execute(
                        update(Broadcast)
                        .where(Broadcast.id == broadcast_id)
                        .values(sent_count=sent, failed_count=failed)
                    )
                    await update_session.commit()

        # Yakuniy yangilash
        async with async_session_factory() as final_session:
            await final_session.execute(
                update(Broadcast)
                .where(Broadcast.id == broadcast_id)
                .values(
                    sent_count=sent,
                    failed_count=failed,
                    status=BroadcastStatus.COMPLETED,
                    completed_at=datetime.now(timezone.utc),
                )
            )
            await final_session.commit()

        logger.success(f"✅ Broadcast #{broadcast_id} tugadi: {sent}/{len(user_ids)} yuborildi")


def _build_inline_kb(json_data: dict | None):
    """JSON dan InlineKeyboardMarkup yaratadi."""
    if not json_data:
        return None

    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

    rows = []
    for row in json_data:
        buttons = []
        for btn in row:
            buttons.append(
                InlineKeyboardButton(text=btn.get("text", ""), url=btn.get("url", ""))
            )
        rows.append(buttons)

    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None
