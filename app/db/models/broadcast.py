# ============================================================
#  app/db/models/broadcast.py — Ommaviy xabar modeli
# ============================================================
"""
Admin paneli orqali barcha foydalanuvchilarga yuboriladigan
ommaviy xabarlar (broadcast) jadvali.

Xabarlar Redis Queue orqali asinxron yuboriladi,
Telegram FloodWait limitlarini avtomatik boshqaradi.
"""
from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    Integer,
    String,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class BroadcastStatus(enum.Enum):
    """Broadcast holatlari."""
    PENDING = "pending"        # Navbatda kutmoqda
    IN_PROGRESS = "in_progress"  # Yuborilmoqda
    COMPLETED = "completed"    # Muvaffaqiyatli tugadi
    FAILED = "failed"          # Xatolik yuz berdi
    CANCELLED = "cancelled"    # Admin tomonidan bekor qilindi


class Broadcast(Base):
    """
    Ommaviy xabar.

    ── Tarkib ───────────────────────────────────────────────
    text          — Xabar matni (HTML/Markdown)
    photo_file_id — Telegram'dagi rasmning file_id'si (ixtiyoriy)
    inline_kb     — Inline tugmalar (JSON: [[{text, url}], ...])
    
    ── Statistika ───────────────────────────────────────────
    total_users   — Jami maqsadli foydalanuvchilar soni
    sent_count    — Muvaffaqiyatli yuborilganlar
    failed_count  — Xatolik tufayli yuborilmaganlar
    
    ── Boshqaruv ────────────────────────────────────────────
    status        — Joriy holat (pending → in_progress → completed)
    created_by    — Xabarni yaratgan admin Telegram ID'si
    """

    __tablename__ = "broadcasts"

    # ── Primary Key ───────────────────────────────────────────
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Ichki auto-increment ID",
    )

    # ── Xabar tarkibi ────────────────────────────────────────
    text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Xabar matni (HTML formatlash bilan)",
    )
    photo_file_id: Mapped[Optional[str]] = mapped_column(
        String(256),
        nullable=True,
        comment="Telegram rasm file_id (bo'lmasa faqat matn yuboriladi)",
    )
    inline_keyboard_json: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        comment="Inline tugmalar — JSON formatda: [[{text, url}], ...]",
    )

    # ── Holat ─────────────────────────────────────────────────
    status: Mapped[BroadcastStatus] = mapped_column(
        Enum(BroadcastStatus, name="broadcast_status_enum", native_enum=False),
        default=BroadcastStatus.PENDING,
        nullable=False,
        comment="Broadcast holati",
    )

    # ── Statistika ────────────────────────────────────────────
    total_users: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Jami maqsadli foydalanuvchilar soni",
    )
    sent_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Muvaffaqiyatli yuborilgan xabarlar",
    )
    failed_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Xatolik tufayli yuborilmagan xabarlar",
    )

    # ── Kim yaratgan ──────────────────────────────────────────
    created_by: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        comment="Broadcast yaratgan admin Telegram ID'si",
    )

    # ── Vaqtlar ───────────────────────────────────────────────
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Yuborish boshlangan vaqt",
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Yuborish tugagan vaqt",
    )

    # ── Jadval sozlamalari ────────────────────────────────────
    __table_args__ = (
        {"comment": "Ommaviy xabarlar — admin broadcast tizimi"},
    )

    def __repr__(self) -> str:
        return (
            f"<Broadcast(id={self.id}, "
            f"status={self.status.value}, "
            f"sent={self.sent_count}/{self.total_users})>"
        )

    @property
    def progress_percent(self) -> float:
        """Yuborish jarayonining foizi."""
        if self.total_users == 0:
            return 0.0
        return round((self.sent_count + self.failed_count) / self.total_users * 100, 1)
