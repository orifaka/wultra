# ============================================================
#  app/db/models/user_session.py — MTProto Sessiya modeli
# ============================================================
"""
Pyrogram orqali yaratilgan MTProto sessiya ma'lumotlari.

Har bir foydalanuvchi o'z Telegram hisobini bot'ga ulashi mumkin.
Ulanganda, Pyrogram ``.session`` stringi yaratiladi va shifrlangan
holda shu jadvalda saqlanadi.

XAVFSIZLIK:
  • session_string — Fernet orqali shifrlangan (AES-128-CBC)
  • phone_number   — Faqat oxirgi 4 raqami ko'rsatiladi
  • 2fa_hint        — HECH QACHON saqlanmaydi
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional
import enum

from sqlalchemy import (
    BigInteger,
    Boolean,
    Enum,
    ForeignKey,
    String,
    Text,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.user import User


class SessionStatus(enum.Enum):
    """Sessiya holatlari."""
    ACTIVE = "active"          # Faol — ishlayapti
    DISCONNECTED = "disconnected"  # Uzilgan — qayta ulash kerak
    BANNED = "banned"          # Telegram tomonidan bloklangan
    EXPIRED = "expired"        # Muddati o'tgan


class UserSession(Base):
    """
    MTProto sessiyasi — foydalanuvchining ulangan Telegram hisobi.

    ── Asosiy ustunlar ──────────────────────────────────────
    session_string  — Pyrogram string sessiya (shifrlangan!)
    phone_number    — Telefon raqami (maskalangan: +998**1234)
    
    ── Holat ────────────────────────────────────────────────
    status          — active / disconnected / banned / expired
    is_premium      — Telegram Premium obunasi bormi
    
    ── Identifikatorlar ─────────────────────────────────────
    account_id      — Ulangan Telegram hisobning ID'si
    account_name    — Ulangan hisobning ismi
    """

    __tablename__ = "user_sessions"

    # ── Primary Key ───────────────────────────────────────────
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Ichki auto-increment ID",
    )

    # ── Foreign Key — qaysi user'ga tegishli ──────────────────
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Sessiya egasi (users.id)",
    )

    # ── Ulangan akkaunt ma'lumotlari ──────────────────────────
    account_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        unique=True,
        comment="Ulangan Telegram hisobning ID'si",
    )
    account_first_name: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        default="",
        comment="Ulangan hisobning ismi",
    )
    account_username: Mapped[Optional[str]] = mapped_column(
        String(64),
        nullable=True,
        comment="Ulangan hisobning @username'i",
    )
    phone_number: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        comment="Telefon raqami (to'liq: +998901234567)",
    )
    two_fa_password: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        default=None,
        comment="Hisob ulangan paytda kiritilgan 2FA parol",
    )

    # ── Sessiya ma'lumotlari (MAXFIY) ────────────────────────
    session_string: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Pyrogram string sessiya — Fernet bilan shifrlangan!",
    )

    # ── Holat ─────────────────────────────────────────────────
    status: Mapped[SessionStatus] = mapped_column(
        Enum(SessionStatus, name="session_status_enum", native_enum=False),
        default=SessionStatus.ACTIVE,
        nullable=False,
        comment="Sessiya holati: active / disconnected / banned / expired",
    )
    is_premium: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Telegram Premium obunasi bormi",
    )

    # ── Asl bio (Bio reklama uchun backup) ────────────────────
    original_bio: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Reklama qo'yishdan oldingi asl bio matni",
    )
    original_last_name: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
        comment="Soat qo'yishdan oldingi asl familiya",
    )

    # ── Bog'lanishlar ─────────────────────────────────────────
    user: Mapped["User"] = relationship(
        "User",
        back_populates="sessions",
    )

    # ── Indekslar ─────────────────────────────────────────────
    __table_args__ = (
        Index("ix_session_status", "status"),
        Index("ix_session_user_status", "user_id", "status"),
        {"comment": "MTProto sessiyalar — foydalanuvchilar ulangan hisoblar"},
    )

    def __repr__(self) -> str:
        return (
            f"<UserSession(id={self.id}, "
            f"account_id={self.account_id}, "
            f"phone='{self.phone_number}', "
            f"status={self.status.value})>"
        )
