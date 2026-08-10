# ============================================================
#  app/userbot/client_manager.py — Pyrogram klient boshqaruvi
# ============================================================
"""
MTProto sessiyalarni yaratish, ulash va boshqarish.
Har bir foydalanuvchi uchun alohida Pyrogram Client yaratiladi.
Session string'lar Fernet bilan shifrlangan holda bazada saqlanadi.
"""
from __future__ import annotations

from typing import Optional

from loguru import logger
from pyrogram import Client
from pyrogram.errors import (
    SessionPasswordNeeded,
    PhoneCodeInvalid,
    PhoneCodeExpired,
    PasswordHashInvalid,
    FloodWait,
    UserDeactivated,
    AuthKeyUnregistered,
)

from app.config import settings
from app.utils.encryption import encrypt_session, decrypt_session

# Faol klientlar keshi: {session_id: Client}
_active_clients: dict[int | str, Client] = {}


async def create_session_client(
    phone: str,
) -> tuple[Client, str | None]:
    """
    Yangi Pyrogram klient yaratadi va telefon raqamga kod yuboradi.

    Returns:
        (client, phone_code_hash) — klient va kod hash
    """
    client = Client(
        name=f"session_{phone}",
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        in_memory=True,
        no_updates=True,
    )
    await client.connect()

    try:
        sent_code = await client.send_code(phone)
        return client, sent_code.phone_code_hash
    except FloodWait as e:
        logger.warning(f"FloodWait: {e.value} soniya kutish kerak")
        raise
    except Exception as e:
        logger.error(f"Kod yuborishda xatolik: {e}")
        await client.disconnect()
        raise


async def verify_code(
    client: Client,
    phone: str,
    code: str,
    phone_code_hash: str,
) -> tuple[bool, bool, str | None]:
    """
    Tasdiqlash kodini tekshiradi.

    Returns:
        (success, needs_2fa, session_string)
    """
    try:
        await client.sign_in(phone, phone_code_hash, code)
        session_string = await client.export_session_string()
        return True, False, session_string
    except SessionPasswordNeeded:
        return False, True, None
    except (PhoneCodeInvalid, PhoneCodeExpired) as e:
        logger.warning(f"Kod xatoligi: {e}")
        return False, False, None


async def verify_2fa(
    client: Client,
    password: str,
) -> tuple[bool, str | None]:
    """
    2FA parolni tekshiradi.

    Returns:
        (success, session_string)
    """
    try:
        await client.check_password(password)
        session_string = await client.export_session_string()
        return True, session_string
    except PasswordHashInvalid:
        return False, None


async def get_client(session_id: int, encrypted_session: str) -> Optional[Client]:
    """
    Mavjud sessiya uchun Pyrogram klient qaytaradi.
    Keshda bo'lsa, keshdan oladi. Yo'q bo'lsa, yangi yaratadi.
    """
    # Keshda bor-yo'qligini tekshirish
    if session_id in _active_clients:
        client = _active_clients[session_id]
        if client.is_connected:
            return client

    # Session string'ni deshifrlash
    session_string = decrypt_session(encrypted_session)
    if not session_string:
        logger.error(f"Session {session_id} deshifrlash xatoligi")
        return None

    try:
        client = Client(
            name=f"user_session_{session_id}",
            api_id=settings.api_id,
            api_hash=settings.api_hash,
            session_string=session_string,
            in_memory=True,
            no_updates=True,
        )
        await client.connect()

        # Peer keshini to'ldirish (Peer id invalid xatoliklarini oldini oladi)
        try:
            async for _ in client.get_dialogs(limit=50):
                pass
        except Exception as e:
            logger.debug(f"Peer cache preload info: {e}")

        # Dispatcher'ni to'xtatish — fon update xatolarini oldini oladi
        try:
            if hasattr(client, "dispatcher") and client.dispatcher:
                await client.dispatcher.stop()
        except Exception:
            pass

        _active_clients[session_id] = client
        return client
    except (UserDeactivated, AuthKeyUnregistered) as e:
        logger.error(f"Session {session_id} yaroqsiz: {e}")
        return None
    except Exception as e:
        logger.error(f"Session {session_id} ulanish xatoligi: {e}")
        return None


async def disconnect_client(session_id: int) -> None:
    """Klientni to'xtatadi va keshdan olib tashlaydi."""
    client = _active_clients.pop(session_id, None)
    if client and client.is_connected:
        try:
            await client.disconnect()
        except Exception:
            pass


async def disconnect_all() -> None:
    """Barcha faol klientlarni to'xtatadi (shutdown uchun)."""
    for sid in list(_active_clients.keys()):
        await disconnect_client(sid)
