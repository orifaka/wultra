# ============================================================
#  app/db/models/required_channel.py — Majburiy obuna modeli
# ============================================================
"""
Botdan foydalanish uchun foydalanuvchilar a'zo bo'lishi shart bo'lgan
Telegram kanallar jadvali. Admin panel orqali boshqariladi.
"""
from __future__ import annotations

from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RequiredChannel(Base):
    """
    Majburiy a'zo bo'linishi kerak bo'lgan Telegram kanallar.
    """
    __tablename__ = "required_channels"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Ichki auto-increment ID",
    )

    channel_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
        index=True,
        comment="Kanal username (@kanal) yoki ID (-100...)",
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Kanal nomi (tugmada ko'rinadi)",
    )

    invite_link: Mapped[str] = mapped_column(
        String(512),
        nullable=False,
        comment="Kanalga taklif havolasi (https://t.me/...)",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Faollik holati",
    )
