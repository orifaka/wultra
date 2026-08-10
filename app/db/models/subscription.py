# ============================================================
#  app/db/models/subscription.py — Obuna modeli
# ============================================================
"""
Telegram Stars orqali to'lanadigan obuna tizimlari.

3 xil tarif:
  • BASIC    — Bepul, cheklangan funksionallik
  • PRO      — Haftasiga 15 Stars
  • ULTIMATE — Haftasiga 30 Stars

Har bir to'lov yangi ``Subscription`` yozuvi yaratadi,
shuning uchun butun obuna tarixi saqlanadi.
"""
from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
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
    from app.db.models.user import User


class SubscriptionPlan(enum.Enum):
    """Mavjud tarif rejalari."""
    BASIC = "basic"        # Bepul — default
    PRO = "pro"            # Haftasiga 15 ⭐ Stars
    ULTIMATE = "ultimate"  # Haftasiga 30 ⭐ Stars


class Subscription(Base):
    """
    Foydalanuvchi obunasi.

    ── Ustunlar ─────────────────────────────────────────────
    plan          — Joriy tarif (BASIC / PRO / ULTIMATE)
    stars_paid    — To'langan Stars miqdori
    is_active     — Hozir faolmi
    expires_at    — Muddati tugash sanasi
    
    ── To'lov ───────────────────────────────────────────────
    invoice_id    — Telegram Invoice payload ID
    charge_id     — Telegram to'lov tasdiqlash ID
    
    ── Admin tomonidan ──────────────────────────────────────
    granted_by    — Admin qo'lda bergan bo'lsa, uning ID'si
    """

    __tablename__ = "subscriptions"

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
        comment="Obuna egasi (users.id)",
    )

    # ── Tarif ma'lumotlari ────────────────────────────────────
    plan: Mapped[SubscriptionPlan] = mapped_column(
        Enum(SubscriptionPlan, name="subscription_plan_enum", native_enum=False),
        default=SubscriptionPlan.BASIC,
        nullable=False,
        comment="Tarif rejasi: basic / pro / ultimate",
    )
    stars_paid: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
        comment="Bu obuna uchun to'langan Telegram Stars soni",
    )

    # ── Holat ─────────────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Joriy obuna faolmi",
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Obuna tugash sanasi (BASIC uchun None)",
    )

    # ── Telegram to'lov identifikatorlari ─────────────────────
    invoice_payload: Mapped[Optional[str]] = mapped_column(
        String(256),
        nullable=True,
        comment="Telegram Invoice payload identifikatori",
    )
    telegram_charge_id: Mapped[Optional[str]] = mapped_column(
        String(256),
        nullable=True,
        unique=True,
        comment="Telegram to'lov tasdiqlash (charge) ID'si",
    )
    provider_charge_id: Mapped[Optional[str]] = mapped_column(
        String(256),
        nullable=True,
        comment="Provider (Stars) charge ID",
    )

    # ── Admin tomonidan berilgan ──────────────────────────────
    granted_by_admin_id: Mapped[Optional[int]] = mapped_column(
        BigInteger,
        nullable=True,
        comment="Admin qo'lda bergan bo'lsa — uning Telegram ID'si",
    )
    grant_reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Admin tomonidan obuna berish sababi",
    )

    # ── Bog'lanishlar ─────────────────────────────────────────
    user: Mapped["User"] = relationship(
        "User",
        back_populates="subscriptions",
    )

    # ── Indekslar ─────────────────────────────────────────────
    __table_args__ = (
        Index("ix_sub_active", "is_active"),
        Index("ix_sub_user_active", "user_id", "is_active"),
        Index("ix_sub_expires", "expires_at"),
        {"comment": "Obunalar tarixi — Telegram Stars to'lovlari"},
    )

    def __repr__(self) -> str:
        return (
            f"<Subscription(id={self.id}, "
            f"user_id={self.user_id}, "
            f"plan={self.plan.value}, "
            f"active={self.is_active}, "
            f"expires={self.expires_at})>"
        )

    # ── Yordamchi metodlar ────────────────────────────────────
    @property
    def is_expired(self) -> bool:
        """Obuna muddati o'tganmi tekshiradi."""
        if self.expires_at is None:
            return False  # BASIC — cheksiz
        from datetime import timezone
        return datetime.now(timezone.utc) > self.expires_at

    @staticmethod
    def stars_price(plan: SubscriptionPlan) -> int:
        """Tarif uchun Telegram Stars narxini qaytaradi."""
        prices = {
            SubscriptionPlan.BASIC: 0,
            SubscriptionPlan.PRO: 15,
            SubscriptionPlan.ULTIMATE: 30,
        }
        return prices.get(plan, 0)
