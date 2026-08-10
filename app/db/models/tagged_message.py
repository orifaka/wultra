# ============================================================
#  app/db/models/tagged_message.py — Tag qilingan xabar modeli
# ============================================================
"""
TagJob jarayonida yuborilgan har bir xabarning yozuvi.

Har bir xabar IDsi saqlanadi, chunki 10 daqiqadan so'ng
fon vazifasi (background task) orqali guruhdan o'chiriladi.
Bu guruhni axlatdan tozalab turadi.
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
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.tag_job import TagJob


class TaggedMessage(Base):
    """
    Tag qilingan xabar — auto-cleanup uchun saqlanadi.

    ── Ustunlar ─────────────────────────────────────────────
    message_id   — Telegram xabar ID'si (guruh ichida)
    chat_id      — Qaysi guruhda joylashgan
    tag_job_id   — Qaysi TagJob'ga tegishli
    
    ── Tozalash ─────────────────────────────────────────────
    is_deleted   — O'chirilganmi (True = muvaffaqiyatli tozalandi)
    delete_after — Qachon o'chirilishi kerak (created_at + 10 min)
    """

    __tablename__ = "tagged_messages"

    # ── Primary Key ───────────────────────────────────────────
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Ichki auto-increment ID",
    )

    # ── Xabar identifikatorlari ───────────────────────────────
    message_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Telegram xabar ID'si",
    )
    chat_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        index=True,
        comment="Guruh/kanal Telegram ID'si",
    )

    # ── Foreign Key — qaysi TagJob ────────────────────────────
    tag_job_id: Mapped[int] = mapped_column(
        ForeignKey("tag_jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Tegishli TagJob (tag_jobs.id)",
    )

    # ── Tozalash holati ───────────────────────────────────────
    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Xabar guruhdan o'chirilganmi",
    )
    delete_after: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="Bu vaqtdan keyin o'chirilishi kerak (10 daqiqa)",
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Haqiqatda o'chirilgan vaqt",
    )

    # ── Bog'lanishlar ─────────────────────────────────────────
    tag_job: Mapped["TagJob"] = relationship(
        "TagJob",
        back_populates="tagged_messages",
    )

    # ── Indekslar ─────────────────────────────────────────────
    __table_args__ = (
        # Tozalash jarayoni uchun: hali o'chirilmagan + vaqti kelganlarni topish
        Index(
            "ix_tagged_pending_delete",
            "is_deleted",
            "delete_after",
        ),
        Index("ix_tagged_chat_msg", "chat_id", "message_id"),
        {"comment": "Tag qilingan xabarlar — auto-cleanup uchun"},
    )

    def __repr__(self) -> str:
        return (
            f"<TaggedMessage(id={self.id}, "
            f"msg_id={self.message_id}, "
            f"chat_id={self.chat_id}, "
            f"deleted={self.is_deleted})>"
        )
