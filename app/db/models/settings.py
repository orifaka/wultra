# ============================================================
#  app/db/models/settings.py — Bot sozlamalari modeli
# ============================================================
"""
Bot uchun global sozlamalar va shablon matnlar jadvali.

Key-Value arxitekturasida ishlaydi:
  • "welcome_text"     → Salomlashish xabari matni
  • "help_text"        → /help komandasi matni
  • "tag_start_word"   → Metka boshlash so'zi (default: "start_text")
  • "ad_template"      → Bio reklama shabloni
  • va boshqalar...

Admin paneli orqali real-time tahrirlash mumkin.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class BotSettings(Base):
    """
    Bot sozlamalari — kalit-qiymat (key-value) jadvali.

    ── Ustunlar ─────────────────────────────────────────────
    key         — Unikal sozlama kaliti (masalan: "welcome_text")
    value       — Sozlama qiymati (uzun matn bo'lishi mumkin)
    description — Admin uchun izoh (bu sozlama nima qiladi)
    category    — Guruhlash uchun kategoriya (ui / system / text)
    """

    __tablename__ = "bot_settings"

    # ── Primary Key ───────────────────────────────────────────
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Ichki auto-increment ID",
    )

    # ── Kalit ─────────────────────────────────────────────────
    key: Mapped[str] = mapped_column(
        String(128),
        unique=True,
        nullable=False,
        index=True,
        comment="Sozlama kaliti (unikal identifikator)",
    )

    # ── Qiymat ────────────────────────────────────────────────
    value: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        comment="Sozlama qiymati (matn, raqam, JSON — hammasi string sifatida)",
    )

    # ── Izoh (admin uchun) ────────────────────────────────────
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Admin uchun tushuntirish — bu sozlama nima qiladi",
    )

    # ── Kategoriya ────────────────────────────────────────────
    category: Mapped[str] = mapped_column(
        String(32),
        default="general",
        nullable=False,
        comment="Sozlama kategoriyasi: general / text / system / ui",
    )

    # ── Jadval sozlamalari ────────────────────────────────────
    __table_args__ = (
        {"comment": "Bot sozlamalari — kalit-qiymat tizimi"},
    )

    def __repr__(self) -> str:
        preview = self.value[:50] + "..." if len(self.value) > 50 else self.value
        return f"<BotSettings(key='{self.key}', value='{preview}')>"
