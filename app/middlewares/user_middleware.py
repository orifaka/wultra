# ============================================================
#  app/middlewares/user_middleware.py — Auto-register middleware
# ============================================================
"""
Har bir xabarda foydalanuvchini bazada bor-yo'qligini tekshiradi.
Yo'q bo'lsa, avtomatik ro'yxatdan o'tkazadi.
Handler'larga ``data["db_user"]`` orqali user obektini uzatadi.
"""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User


class UserMiddleware(BaseMiddleware):
    """Foydalanuvchini avtomatik ro'yxatdan o'tkazadi."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        session: AsyncSession | None = data.get("session")
        tg_user: TgUser | None = data.get("event_from_user")

        if session and tg_user and not tg_user.is_bot:
            # Bazadan qidirish
            stmt = select(User).where(User.telegram_id == tg_user.id)
            result = await session.execute(stmt)
            db_user = result.scalar_one_or_none()

            if db_user is None:
                # Yangi foydalanuvchi — ro'yxatdan o'tkazish
                db_user = User(
                    telegram_id=tg_user.id,
                    username=tg_user.username,
                    full_name=tg_user.full_name or "",
                    language_code=tg_user.language_code or "uz",
                    is_active=True,
                )
                session.add(db_user)
                await session.flush()
            else:
                # Mavjud user — ma'lumotlarni yangilash
                db_user.username = tg_user.username
                db_user.full_name = tg_user.full_name or db_user.full_name
                db_user.is_active = True

            data["db_user"] = db_user

        return await handler(event, data)
