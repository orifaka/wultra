# ============================================================
#  app/db/models/user.py — Foydalanuvchi modeli
# ============================================================
"""
Botdan foydalanuvchilar jadvali.

Har bir foydalanuvchi haqida asosiy ma'lumotlarni saqlaydi:
  • Telegram profil ma'lumotlari
  • Referral tizimi (kim taklif qilgan)
  • Bot ichidagi holati (faol / bloklangan)
  • Til sozlamalari
"""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import BigInteger, Boolean, Integer, String, Text, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.user_session import UserSession
    from app.db.models.subscription import Subscription
    from app.db.models.bio_ad import BioAd
    from app.db.models.profile_clock import ProfileClock


class User(Base):
    """
    Bot foydalanuvchisi.

    ── Asosiy ustunlar ──────────────────────────────────────
    telegram_id   — Telegram'dagi unikal raqamli ID (o'zgarmas)
    username      — @username (None bo'lishi mumkin)
    full_name     — Ism + Familiya
    language_code — Telegram tilini aniqlash uchun (uz, en, ru ...)
    
    ── Holat ────────────────────────────────────────────────
    is_active     — Bot'ni bloklaganmi yoki yo'qmi
    is_admin      — Maxfiy admin panelga kirish huquqi
    
    ── Referral ─────────────────────────────────────────────
    referred_by   — Kim taklif qilgan (boshqa user'ning telegram_id'si)
    """

    __tablename__ = "users"

    # ── Primary Key ───────────────────────────────────────────
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Ichki auto-increment ID",
    )

    # ── Telegram identifikatorlari ────────────────────────────
    telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        unique=True,
        nullable=False,
        index=True,
        comment="Telegram foydalanuvchi ID'si (unikal, o'zgarmas)",
    )
    username: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        index=True,
        comment="@username — bo'lmasligi mumkin",
    )
    full_name: Mapped[str] = mapped_column(
        String(256),
        nullable=False,
        default="",
        comment="Ism + Familiya (Telegram'dan olinadi)",
    )
    language_code: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        default="uz",
        comment="Foydalanuvchi tili (ISO 639-1)",
    )

    # ── Holat bayroqchalar ────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Bot'ni bloklamagan — True, bloklagan — False",
    )
    is_admin: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Admin panelga kirish huquqi",
    )

    # ── Referral ──────────────────────────────────────────────
    referred_by: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        comment="Taklif qilgan foydalanuvchining Telegram ID'si",
    )

    # ── Deep Link boshlang'ich parametri ──────────────────────
    start_payload: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
        comment="/start parametri (tracking uchun)",
    )

    # ── Metka sozlamalari ─────────────────────────────────────
    tag_batch_size: Mapped[int] = mapped_column(
        Integer,
        default=5,
        nullable=False,
        comment="Metka soni: 1, 2, 3, 5, 10",
    )
    tag_mode: Mapped[str] = mapped_column(
        String(32),
        default="standard",
        nullable=False,
        comment="Metka uslubi: standard (oddiy) | words (turli so'zlar)",
    )
    tag_words: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        default="",
        comment="Foydalanuvchi so'zlar ro'yxati (JSON)",
    )

    # ── Bog'lanishlar (Relationships) ─────────────────────────
    # Bitta foydalanuvchining bir nechta MTProto sessiyasi bo'lishi mumkin
    sessions: Mapped[List["UserSession"]] = relationship(
        "UserSession",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # Obuna tarixi
    subscriptions: Mapped[List["Subscription"]] = relationship(
        "Subscription",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="Subscription.created_at.desc()",
    )

    # Bio reklama
    bio_ads: Mapped[List["BioAd"]] = relationship(
        "BioAd",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # Profil soati
    profile_clock: Mapped[Optional["ProfileClock"]] = relationship(
        "ProfileClock",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # ── Indekslar ─────────────────────────────────────────────
    __table_args__ = (
        Index("ix_users_active_admin", "is_active", "is_admin"),
        {"comment": "Bot foydalanuvchilari — asosiy jadval"},
    )

    def __repr__(self) -> str:
        return (
            f"<User(id={self.id}, "
            f"telegram_id={self.telegram_id}, "
            f"username='{self.username}', "
            f"is_active={self.is_active})>"
        )
