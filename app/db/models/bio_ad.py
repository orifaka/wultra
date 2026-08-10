# ============================================================
#  app/db/models/bio_ad.py — Bio reklama modeli
# ============================================================
"""
Viral marketing tizimi — foydalanuvchi hisobini ulaganda,
uning Telegram bio (About) qismiga reklama matni yoziladi:

    "@bot_nomi yordamida qo'yildi (qoldi: X kun)"

APScheduler orqali har kuni taymer kamayib boradi.
7 kundan keyin asl bio qaytariladi va reklama olib tashlanadi.
"""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.user import User


class BioAd(Base):
    """
    Bio reklama yozuvi.

    ── Asosiy ───────────────────────────────────────────────
    session_id    — Qaysi MTProto sessiya orqali yozilgan
    original_bio  — Reklama qo'yishdan oldingi asl bio matni
    ad_text       — Hozir qo'yilgan reklama matni
    
    ── Taymer ───────────────────────────────────────────────
    days_remaining — Qolgan kunlar soni (har kuni kamayadi)
    expires_at     — Reklama olib tashlanadigan sana
    
    ── Holat ────────────────────────────────────────────────
    is_active      — Hozir bio'da reklama bormi
    is_restored    — Asl bio qaytarilganmi
    """

    __tablename__ = "bio_ads"

    # ── Primary Key ───────────────────────────────────────────
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Ichki auto-increment ID",
    )

    # ── Foreign Key ───────────────────────────────────────────
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Bio reklama egasi (users.id)",
    )

    # ── Sessiya ───────────────────────────────────────────────
    session_id: Mapped[int] = mapped_column(
        ForeignKey("user_sessions.id", ondelete="SET NULL"),
        nullable=True,
        comment="Qaysi MTProto sessiya orqali yozilgan",
    )

    # ── Asl bio ───────────────────────────────────────────────
    original_bio: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Reklama qo'yishdan oldingi asl bio matni (qaytarish uchun)",
    )

    # ── Reklama matni ─────────────────────────────────────────
    ad_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Hozir bio'da turgan reklama matni",
    )

    # ── Taymer ────────────────────────────────────────────────
    days_remaining: Mapped[int] = mapped_column(
        Integer,
        default=7,
        nullable=False,
        comment="Reklama qolgan kunlar soni (7 dan boshlab kamayadi)",
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="Reklama boshlangan sana",
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="Reklama olib tashlanadigan sana (7 kun keyin)",
    )

    # ── Holat ─────────────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Hozir bio'da reklama bormi",
    )
    is_restored: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Asl bio muvaffaqiyatli qaytarilganmi",
    )

    # ── Bog'lanishlar ─────────────────────────────────────────
    user: Mapped["User"] = relationship(
        "User",
        back_populates="bio_ads",
    )

    # ── Indekslar ─────────────────────────────────────────────
    __table_args__ = (
        Index("ix_bioad_active", "is_active"),
        Index("ix_bioad_expires", "expires_at"),
        Index("ix_bioad_user_active", "user_id", "is_active"),
        {"comment": "Bio reklamalar — viral marketing tizimi"},
    )

    def __repr__(self) -> str:
        return (
            f"<BioAd(id={self.id}, "
            f"user_id={self.user_id}, "
            f"days_left={self.days_remaining}, "
            f"active={self.is_active})>"
        )
