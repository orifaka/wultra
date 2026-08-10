# ============================================================
#  app/db/base.py — SQLAlchemy deklarativ baza (Base)
# ============================================================
"""
Barcha modellar uchun umumiy ``Base`` klass.
Alembic ham shu ``Base.metadata`` dan foydalanadi.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
)


class Base(DeclarativeBase):
    """
    Umumiy deklarativ baza.
    
    Barcha jadvallar avtomatik ravishda ``created_at`` va ``updated_at``
    ustunlarini oladi — har bir yozuv qachon yaratilgan va oxirgi marta
    o'zgartirilganini kuzatish uchun.
    """

    # ── Umumiy vaqt tamg'alari (timestamps) ───────────────────
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Yozuv yaratilgan vaqti",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="Oxirgi o'zgartirilgan vaqti",
    )
