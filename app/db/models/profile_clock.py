# ============================================================
#  app/db/models/profile_clock.py — Profil soati modeli
# ============================================================
"""
Pro/Ultimate foydalanuvchilar uchun Profil Soati funksiyasi.

Pro tarifi uchun: 25 xil maxsus shrift
Ultimate tarifi uchun: 60 xil lyuks dizayndagi shriftlar
"""
from __future__ import annotations

import enum
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    Boolean,
    Enum,
    ForeignKey,
    String,
    Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.user import User


class ClockFontStyle(enum.Enum):
    """
    Mavjud Unicode shrift uslublari (Jami 60 xil).
    """
    # ── Pro shriftlar (25 ta) ──────────────────────────────────
    BOLD = "bold"
    CIRCLE_WHITE = "circle_white"
    FULLWIDTH = "fullwidth"
    MONOSPACE = "monospace"
    SANS_SERIF = "sans_serif"
    SANS_BOLD = "sans_bold"
    DOUBLE_STRUCK = "double_struck"
    HACKER = "hacker"
    SUBSCRIPT = "subscript"
    SUPERSCRIPT = "superscript"
    ROMAN = "roman"
    EMOJI = "emoji"
    BRAILLE = "braille"
    SQUARE = "square"
    PARENTHESES = "parentheses"
    DOT_NUM = "dot_num"
    ARABIC_INDIC = "arabic_indic"
    EASTERN_ARABIC = "eastern_arabic"
    BENGALI = "bengali"
    DEVANAGARI = "devanagari"
    GUJARATI = "gujarati"
    GURMUKHI = "gurmukhi"
    TIBETAN = "tibetan"
    KHMER = "khmer"
    MYANMAR = "myanmar"

    # ── Ultimate qo'shimcha shriftlar (35 ta -> Jami 60 ta) ──
    CIRCLE_BLACK = "circle_black"
    STRIKE = "strike"
    UNDERLINE = "underline"
    DOUBLE_UNDER = "double_under"
    OVERLINE = "overline"
    SLASH = "slash"
    CROSS = "cross"
    DOT_ABOVE = "dot_above"
    DOT_BELOW = "dot_below"
    TILDE = "tilde"
    CIRCUMFLEX = "circumflex"
    DIAMOND = "diamond"
    STAR = "star"
    SPARKLE = "sparkle"
    HEART = "heart"
    FLOWER = "flower"
    BRACKET_JP = "bracket_jp"
    CORNER_JP = "corner_jp"
    WHITE_CORNER = "white_corner"
    DOUBLE_BOX = "double_box"
    KOREAN_CIRCLE = "korean_circle"
    CIRCLED_ITALIC = "circled_italic"
    ARROWS_FRAME = "arrows_frame"
    BUBBLE_DARK = "bubble_dark"
    BUBBLE_LIGHT = "bubble_light"
    FIRE_STYLE = "fire_style"
    GEM_STYLE = "gem_style"
    CROWN_STYLE = "crown_style"
    LIGHTNING_STYLE = "lightning_style"
    ROCKET_STYLE = "rocket_style"
    MUSIC_STYLE = "music_style"
    CLOVER_STYLE = "clover_style"
    TARGET_STYLE = "target_style"
    SHIELD_STYLE = "shield_style"
    BELL_STYLE = "bell_style"


# ── Pro shriftlar ro'yxati (25 ta) ────────────────────────────
PRO_FONTS = {
    ClockFontStyle.BOLD,
    ClockFontStyle.CIRCLE_WHITE,
    ClockFontStyle.FULLWIDTH,
    ClockFontStyle.MONOSPACE,
    ClockFontStyle.SANS_SERIF,
    ClockFontStyle.SANS_BOLD,
    ClockFontStyle.DOUBLE_STRUCK,
    ClockFontStyle.HACKER,
    ClockFontStyle.SUBSCRIPT,
    ClockFontStyle.SUPERSCRIPT,
    ClockFontStyle.ROMAN,
    ClockFontStyle.EMOJI,
    ClockFontStyle.BRAILLE,
    ClockFontStyle.SQUARE,
    ClockFontStyle.PARENTHESES,
    ClockFontStyle.DOT_NUM,
    ClockFontStyle.ARABIC_INDIC,
    ClockFontStyle.EASTERN_ARABIC,
    ClockFontStyle.BENGALI,
    ClockFontStyle.DEVANAGARI,
    ClockFontStyle.GUJARATI,
    ClockFontStyle.GURMUKHI,
    ClockFontStyle.TIBETAN,
    ClockFontStyle.KHMER,
    ClockFontStyle.MYANMAR,
}

ULTIMATE_FONTS = set(ClockFontStyle)  # Barcha 60 ta shrift


class ProfileClock(Base):
    """
    Profil soati sozlamalari.
    """

    __tablename__ = "profile_clocks"

    # ── Primary Key ───────────────────────────────────────────
    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="Ichki auto-increment ID",
    )

    # ── Foreign Key (1:1 — bitta userda bitta soat) ───────────
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        comment="Soat egasi (users.id) — unikal, faqat bitta",
    )

    # ── Sessiya ───────────────────────────────────────────────
    session_id: Mapped[int] = mapped_column(
        ForeignKey("user_sessions.id", ondelete="SET NULL"),
        nullable=True,
        comment="Qaysi MTProto sessiya orqali yangilanadi",
    )

    # ── Shrift uslubi ─────────────────────────────────────────
    font_style: Mapped[ClockFontStyle] = mapped_column(
        Enum(ClockFontStyle, name="clock_font_style_enum", native_enum=False),
        default=ClockFontStyle.BOLD,
        nullable=False,
        comment="Tanlangan Unicode shrift uslubi",
    )

    # ── Holat ─────────────────────────────────────────────────
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Soat hozir yoqilganmi (APScheduler boshqaradi)",
    )

    # ── Asl familiya (qaytarish uchun backup) ─────────────────
    original_last_name: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
        comment="Soat qo'yishdan oldingi asl familiya matni",
    )

    # ── Ajratgich ─────────────────────────────────────────────
    separator: Mapped[str] = mapped_column(
        String(8),
        default=" | ",
        nullable=False,
        comment="Familiya va soat orasidagi ajratgich belgi",
    )

    # ── Ogohlantirish tasdiqlash ──────────────────────────────
    disclaimer_accepted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="Foydalanuvchi Telegram limitlari haqida ogohlantirishni qabul qildimi",
    )

    # ── Bog'lanishlar ─────────────────────────────────────────
    user: Mapped["User"] = relationship(
        "User",
        back_populates="profile_clock",
    )

    # ── Jadval sozlamalari ────────────────────────────────────
    __table_args__ = (
        Index("ix_clock_enabled", "is_enabled"),
        {"comment": "Profil soati sozlamalari — har daqiqada yangilanadi"},
    )

    def __repr__(self) -> str:
        return (
            f"<ProfileClock(id={self.id}, "
            f"user_id={self.user_id}, "
            f"font={self.font_style.value}, "
            f"enabled={self.is_enabled})>"
        )
