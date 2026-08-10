# ============================================================
#  app/db/models/tag_job.py — Metka (Taglash) vazifasi modeli
# ============================================================
"""
"Ultra tez" metka (taglash) dvigatelining vazifalar jadvali.

Guruh admini ``start_text`` yozganda yangi TagJob yaratiladi.
Userbot guruhdagi barcha a'zolarni 1 soniyada 5 tadan,
JITTER (tasodifiy kechikish) bilan tag qiladi.

Har bir tag qilingan xabar ``TaggedMessage`` jadvalida saqlanadi
va 10 daqiqadan so'ng fon vazifasi orqali o'chiriladi.
"""
from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.tagged_message import TaggedMessage


class TagJobStatus(enum.Enum):
    """Metka vazifasi holatlari."""
    QUEUED = "queued"          # Navbatda
    RUNNING = "running"        # Ishlayapti
    PAUSED = "paused"          # To'xtatilgan
    COMPLETED = "completed"    # Tugadi
    FAILED = "failed"          # Xatolik
    CANCELLED = "cancelled"    # Bekor qilindi


class TagJob(Base):
    """
    Bitta metka vazifasi — bir guruhda barcha a'zolarni tag qilish.

    ── Asosiy ───────────────────────────────────────────────
    chat_id        — Qaysi guruhda tag qilinmoqda
    triggered_by   — Kim boshlagan (guruh admini)
    session_id     — Qaysi MTProto sessiya ishlatilmoqda
    
    ── Statistika ───────────────────────────────────────────
    total_members  — Guruhdagi jami a'zolar soni
    tagged_count   — Hozircha tag qilinganlar
    
    ── Anti-spam sozlamalari ────────────────────────────────
    batch_size     — Har bir xabarda nechta user tag qilinadi (default: 5)
    jitter_min     — Minimal kechikish (soniya, default: 1.5)
    jitter_max     — Maksimal kechikish (soniya, default: 3.5)
    """

    __tablename__ = "tag_jobs"

    # ── Primary Key ───────────────────────────────────────────
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Ichki auto-increment ID",
    )

    # ── Guruh va foydalanuvchi ────────────────────────────────
    chat_id: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        index=True,
        comment="Telegram guruh/kanal ID'si",
    )
    chat_title: Mapped[str] = mapped_column(
        String(256),
        nullable=False,
        default="",
        comment="Guruh nomi (logging uchun)",
    )
    triggered_by: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        comment="Tag boshlagan admin Telegram ID'si",
    )

    # ── Sessiya ───────────────────────────────────────────────
    session_id: Mapped[int] = mapped_column(
        ForeignKey("user_sessions.id", ondelete="SET NULL"),
        nullable=True,
        comment="Ishlatilayotgan MTProto sessiya (user_sessions.id)",
    )

    # ── Holat ─────────────────────────────────────────────────
    status: Mapped[TagJobStatus] = mapped_column(
        Enum(TagJobStatus, name="tag_job_status_enum", native_enum=False),
        default=TagJobStatus.QUEUED,
        nullable=False,
        comment="Vazifa holati: queued → running → completed",
    )

    # ── Statistika ────────────────────────────────────────────
    total_members: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Guruhdagi jami a'zolar soni",
    )
    tagged_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Hozircha tag qilinganlar soni",
    )

    # ── Anti-spam konfiguratsiyasi ────────────────────────────
    batch_size: Mapped[int] = mapped_column(
        Integer,
        default=5,
        nullable=False,
        comment="Har bir xabarda nechta user mention qilinadi",
    )
    jitter_min: Mapped[float] = mapped_column(
        default=1.5,
        nullable=False,
        comment="Minimal tasodifiy kechikish (soniya)",
    )
    jitter_max: Mapped[float] = mapped_column(
        default=3.5,
        nullable=False,
        comment="Maksimal tasodifiy kechikish (soniya)",
    )

    # ── Qo'shimcha xabar matni va Uslub ──────────────────────
    custom_text: Mapped[Optional[str]] = mapped_column(
        String(1024),
        nullable=True,
        default="",
        comment="Foydalanuvchi kiritgan tag xabari matni",
    )
    tag_mode: Mapped[str] = mapped_column(
        String(32),
        default="standard",
        nullable=False,
        comment="Metka uslubi: standard | words",
    )
    words_list: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        default="",
        comment="Metkada ishlatilgan so'zlar (JSON)",
    )

    # ── Vaqtlar ───────────────────────────────────────────────
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Tag jarayoni boshlangan vaqt",
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Tag jarayoni tugagan vaqt",
    )

    # ── Bog'lanishlar ─────────────────────────────────────────
    # Shu job'da tag qilingan barcha xabarlar
    tagged_messages: Mapped[List["TaggedMessage"]] = relationship(
        "TaggedMessage",
        back_populates="tag_job",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # ── Indekslar ─────────────────────────────────────────────
    __table_args__ = (
        Index("ix_tagjob_chat_status", "chat_id", "status"),
        Index("ix_tagjob_triggered", "triggered_by"),
        {"comment": "Metka (taglash) vazifalari — guruh a'zolarini tag qilish"},
    )

    def __repr__(self) -> str:
        return (
            f"<TagJob(id={self.id}, "
            f"chat_id={self.chat_id}, "
            f"status={self.status.value}, "
            f"tagged={self.tagged_count}/{self.total_members})>"
        )

    @property
    def progress_percent(self) -> float:
        """Tag jarayonining foizi."""
        if self.total_members == 0:
            return 0.0
        return round(self.tagged_count / self.total_members * 100, 1)
