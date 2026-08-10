# ============================================================
#  app/utils/helpers.py — Umumiy yordamchi funksiyalar
# ============================================================
"""Har xil yordamchi (utility) funksiyalar."""
from __future__ import annotations

from datetime import datetime

import pytz

from app.config import settings


def now_tashkent() -> datetime:
    """Hozirgi Asia/Tashkent vaqtini qaytaradi."""
    tz = pytz.timezone(settings.timezone)
    return datetime.now(tz)


def format_time_hm(dt: datetime | None = None) -> str:
    """Vaqtni HH:MM formatida qaytaradi (Toshkent vaqti)."""
    if dt is None:
        dt = now_tashkent()
    return dt.strftime("%H:%M")


def format_datetime(dt: datetime | None = None) -> str:
    """Vaqtni to'liq formatda qaytaradi."""
    if dt is None:
        dt = now_tashkent()
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_remaining_time(expires_at: datetime) -> str:
    """Qolgan vaqtni chiroyli formatda qaytaradi."""
    now = now_tashkent()
    if expires_at.tzinfo is None:
        expires_at = pytz.timezone(settings.timezone).localize(expires_at)
    
    delta = expires_at - now
    if delta.total_seconds() <= 0:
        return "⏰ Muddat tugagan"
    
    days = delta.days
    hours = delta.seconds // 3600
    minutes = (delta.seconds % 3600) // 60
    
    parts = []
    if days > 0:
        parts.append(f"{days} kun")
    if hours > 0:
        parts.append(f"{hours} soat")
    if minutes > 0 and days == 0:
        parts.append(f"{minutes} daqiqa")
    
    return " ".join(parts) if parts else "1 daqiqadan kam"


def plan_emoji(plan_name: str) -> str:
    """Tarif nomiga mos emoji qaytaradi."""
    emojis = {
        "basic": "🆓",
        "pro": "⭐",
        "ultimate": "👑",
    }
    return emojis.get(plan_name.lower(), "📦")


def truncate_text(text: str, max_len: int = 50) -> str:
    """Matnni qisqartiradi."""
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."
