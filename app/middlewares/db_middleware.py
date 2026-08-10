# ============================================================
#  app/middlewares/db_middleware.py — DB session middleware
# ============================================================
"""
Har bir handler chaqirilganda avtomatik ravishda
DB session yaratib, ``data["session"]`` orqali uzatadi.
Handler tugagach session commit/rollback/close qilinadi.
"""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from loguru import logger

from app.db.session import async_session_factory


class DbSessionMiddleware(BaseMiddleware):
    """Handler'larga SQLite session beradi."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        async with async_session_factory() as session:
            data["session"] = session
            try:
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception as e:
                await session.rollback()
                logger.error(f"❌ Database error in handler: {e}")
                raise
