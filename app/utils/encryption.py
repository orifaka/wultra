# ============================================================
#  app/utils/encryption.py — Fernet shifrlash/deshifrlash
# ============================================================
"""
MTProto session string'larni xavfsiz saqlash uchun
Fernet (AES-128-CBC) shifrlash.

Ishlatilishi::

    from app.utils.encryption import encrypt_session, decrypt_session

    encrypted = encrypt_session("session_string_here")
    original  = decrypt_session(encrypted)
"""
from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken
from loguru import logger

from app.config import settings

# Fernet kalitni bir marta yaratamiz
_fernet = Fernet(settings.encryption_key.encode())


def encrypt_session(plain_text: str) -> str:
    """Session string'ni shifrlaydi (AES-128-CBC)."""
    return _fernet.encrypt(plain_text.encode("utf-8")).decode("utf-8")


def decrypt_session(encrypted_text: str) -> str | None:
    """
    Shifrlangan session string'ni qaytaradi.
    
    Agar kalit noto'g'ri yoki ma'lumot buzilgan bo'lsa, None qaytaradi.
    """
    try:
        return _fernet.decrypt(encrypted_text.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        logger.error("🔐 Session deshifrlash xatoligi — kalit noto'g'ri yoki ma'lumot buzilgan")
        return None


def mask_phone(phone: str) -> str:
    """
    Telefon raqamni maskalaydi: +998901234567 → +998***4567
    
    Xavfsizlik uchun — faqat oxirgi 4 raqam ko'rinadi.
    """
    if len(phone) < 6:
        return "***"
    return phone[:4] + "***" + phone[-4:]
