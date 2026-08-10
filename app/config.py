# ============================================================
#  app/config.py — Markaziy konfiguratsiya (Pydantic Settings)
# ============================================================
"""
.env fayldan barcha sozlamalarni yuklaydi va validatsiya qiladi.
Loyihaning istalgan joyidan ``from app.config import settings`` orqali
import qilish mumkin.
"""
from __future__ import annotations

from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Loyihaning ildiz papkasi (app/ dan bir daraja yuqori)
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Barcha muhit o'zgaruvchilarini bitta joyda boshqaradi."""

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── Telegram Bot ──────────────────────────────────────────
    bot_token: str = Field(..., description="BotFather'dan olingan token")
    bot_username: str = Field("saas_bot", description="Bot username (@siz)")

    # ── Admin ID'lar ──────────────────────────────────────────
    admin_ids: List[int] = Field(
        default_factory=list,
        description="Bosh adminlar Telegram ID'lari (vergul bilan)",
    )

    @field_validator("admin_ids", mode="before")
    @classmethod
    def _parse_admin_ids(cls, value):
        """``ADMIN_IDS=111,222`` formatini ``[111, 222]`` ga o'zgartiradi."""
        if isinstance(value, str):
            return [int(x.strip()) for x in value.split(",") if x.strip()]
        if isinstance(value, int):
            return [value]
        return value

    # ── PostgreSQL ────────────────────────────────────────────
    database_url: str = Field(
        "postgresql+asyncpg://postgres:password@localhost:5432/saas_bot",
        description="SQLAlchemy async DSN",
    )

    # ── Redis ─────────────────────────────────────────────────
    redis_url: str = Field(
        "redis://localhost:6379/0",
        description="Redis ulanish satri",
    )

    # ── Pyrogram (MTProto) ────────────────────────────────────
    api_id: int = Field(..., description="my.telegram.org → API ID")
    api_hash: str = Field(..., description="my.telegram.org → API Hash")

    # ── Xavfsizlik ────────────────────────────────────────────
    encryption_key: str = Field(
        ...,
        description="Fernet kaliti — sessiya ma'lumotlarini shifrlash uchun",
    )

    # ── Sessiya fayllari yo'li ────────────────────────────────
    sessions_dir: Path = Field(
        default=BASE_DIR / "sessions",
        description="Pyrogram .session fayllar saqlanadigan papka",
    )

    # ── Vaqt zonasi ───────────────────────────────────────────
    timezone: str = Field("Asia/Tashkent", description="Standart vaqt zonasi")

    # ── Proxy (api.telegram.org uchun) ────────────────────────
    bot_api_proxy: str = Field(
        "",
        description="Bot API uchun proxy (masalan: socks5://127.0.0.1:10808 yoki http://127.0.0.1:1080)",
    )


# Singleton — barcha joydan shu instance ishlatiladi
settings = Settings()  # type: ignore[call-arg]
