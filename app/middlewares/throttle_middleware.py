# ============================================================
#  app/middlewares/throttle_middleware.py — Anti-spam middleware
# ============================================================
"""
In-memory rate limiting (Redis talab qilmaydi).
Har bir user uchun minimal interval — 0.5 soniya.
Oddiy dict + time.monotonic() ishlatadi — server qayta ishga
tushganda counter tozalanadi (bu yetarli).
"""
from __future__ import annotations

import time
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject


class ThrottleMiddleware(BaseMiddleware):
    """So'rovlarni cheklash — spam himoya (in-memory)."""

    def __init__(self, rate_limit: float = 0.5, **kwargs):
        """
        Args:
            rate_limit: Minimal interval (soniya). Default: 0.5s
            **kwargs: Ortga mos kelish uchun (redis_url va h.k.)
        """
        self.rate_limit = rate_limit
        # {user_id: last_request_time}
        self._timestamps: dict[int, float] = {}
        # Xotirani tozalash uchun counter
        self._cleanup_counter = 0

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        now = time.monotonic()
        user_id = user.id

        # Oxirgi so'rov vaqtini tekshirish
        last_time = self._timestamps.get(user_id, 0)
        if now - last_time < self.rate_limit:
            # So'rov juda tez — bloklash (javob bermaslik)
            return None

        self._timestamps[user_id] = now

        # Har 500 ta so'rovda eski yozuvlarni tozalash
        self._cleanup_counter += 1
        if self._cleanup_counter >= 500:
            self._cleanup_counter = 0
            cutoff = now - 60  # 1 daqiqadan eski yozuvlarni o'chirish
            self._timestamps = {
                uid: ts for uid, ts in self._timestamps.items()
                if ts > cutoff
            }

        return await handler(event, data)
