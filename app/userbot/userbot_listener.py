# ============================================================
#  app/userbot/userbot_listener.py — Userbot avtonom guruh eshituvchi
# ============================================================
"""
Ulangan hisoblar (Userbot) guruhlardagi 'start', '/tag', 'metka' va 'stop'
buyruqlarini bot guruhga qo'shilmagan bo'lsa ham avtonom tarzda ushlaydi.

Shartlar:
1. Hisob o'sha guruhda ADMIN bo'lsa (yoki hisob egasi o'zi buyruq bersa).
2. Bot guruhda bo'lmagan holatlarda tag boshlanishida botni guruhga qo'shish
   maslahati va spamga qarshi himoya tavsiyasi avtomatik taqdim etiladi.
"""
from __future__ import annotations

import asyncio
import html
import time
from typing import Dict, Optional

from aiogram import Bot
from loguru import logger
from pyrogram import Client, filters
from pyrogram.enums import ChatType, ChatMemberStatus, ParseMode
from pyrogram.handlers import MessageHandler
from pyrogram.types import Message as PyMessage
from sqlalchemy import select

from app.config import settings
from app.db.models.user import User
from app.db.models.user_session import UserSession, SessionStatus
from app.db.models.tag_job import TagJob, TagJobStatus
from app.db.session import async_session_factory
from app.services.tag_words_service import get_user_tag_words, serialize_words
from app.services.user_service import get_user_active_plan
from app.userbot.tag_engine import run_tag_job, request_cancel
from app.utils.encryption import decrypt_session
from app.utils.emojis import (
    PE_TAG,
    PE_CHAT,
    PE_HOURGLASS,
    PE_CHART,
    PE_DICE,
    PE_BULLET,
    PE_STOP,
    PE_CHECK,
    PE_USERS,
    PE_BROOM,
    PE_CROSS,
    PE_WARNING,
    PE_INFO,
    PE_CLOCK,
    PE_STAR,
)

START_WORDS = {"start", "tag", "metka", "boshla", "/start", "/tag", "/metka"}
STOP_WORDS = {"stop", "to'xtat", "toxtat", "/stop", "/tagstop", "/metkastop"}

# Faol tag joblar: {chat_id: {"job_id": int, "session_id": int, "user_telegram_id": int, "triggered_by": int}}
_active_userbot_jobs: Dict[int, dict] = {}
# Faol listener klientlar: {session_id: Client}
_listener_clients: Dict[int, Client] = {}


async def _send_pm_to_user(user_id: int, text: str) -> None:
    """Foydalanuvchining bot shaxsiyiga (@wultrabot PM) xabar yuboradi."""
    if not user_id:
        return
    try:
        bot = Bot(token=settings.bot_token)
        try:
            await bot.send_message(
                chat_id=user_id,
                text=text,
                parse_mode=ParseMode.HTML,
            )
        finally:
            await bot.session.close()
    except Exception as e:
        logger.debug(f"Bot shaxsiyiga xabar yuborishda xatolik (user_id={user_id}): {e}")


def _is_start(text: str | None) -> bool:
    if not text:
        return False
    clean = text.strip().lower()
    first_word = clean.split()[0].split("@")[0]
    return first_word in START_WORDS


def _is_stop(text: str | None) -> bool:
    if not text:
        return False
    clean = text.strip().lower()
    first_word = clean.split()[0].split("@")[0]
    return first_word in STOP_WORDS


def _extract_custom_text(raw_text: str | None) -> str:
    if not raw_text:
        return ""
    text = raw_text.strip()
    parts = text.split(maxsplit=1)
    if len(parts) > 1:
        custom = parts[1].strip()
        if (custom.startswith('"') and custom.endswith('"')) or (custom.startswith("'") and custom.endswith("'")):
            custom = custom[1:-1].strip()
        elif (custom.startswith('«') and custom.endswith('»')) or (custom.startswith('“') and custom.endswith('”')):
            custom = custom[1:-1].strip()
        return custom[:1000]
    return ""


async def _on_group_message(client: Client, message: PyMessage) -> None:
    """Guruhda kelgan xabarlarni eshitish va tahlil qilish."""
    if not message.text or not message.chat:
        return
    if message.chat.type not in (ChatType.GROUP, ChatType.SUPERGROUP):
        return

    session_id = getattr(client, "_session_id", None)
    if not session_id:
        return

    chat_id = message.chat.id
    text = message.text.strip()

    from_user_id = message.from_user.id if message.from_user else 0
    me_user = getattr(client, "me", None)
    me_id = me_user.id if me_user else None
    is_self = (me_id is not None and me_id == from_user_id)

    # 1. Stop buyrug'i
    if _is_stop(text):
        if chat_id in _active_userbot_jobs:
            active_info = _active_userbot_jobs[chat_id]
            # Faqat metkani bajarayotgan userbot to'xtatish haqida shaxsiy botga xabar yuboradi
            if session_id == active_info.get("session_id"):
                request_cancel(active_info["job_id"])
                user_tg_id = active_info.get("user_telegram_id")
                if user_tg_id:
                    asyncio.create_task(
                        _send_pm_to_user(
                            user_tg_id,
                            f"{PE_STOP} <b>Guruhdagi metka jarayoni to'xtatildi!</b>\n\n"
                            f"{PE_USERS} Guruh: <b>{html.escape(message.chat.title or '')}</b>",
                        )
                    )
        return

    # 2. Start buyrug'i
    if not _is_start(text):
        return

    # MUKAMMAL SHART: Faqat xabar yozgan foydalanuvchining o'z hisobi (userbot'i) buyruqni bajaradi!
    if not is_self:
        return

    if chat_id in _active_userbot_jobs:
        return  # Allaqachon ushbu guruhda metka ishlamoqda

    async with async_session_factory() as session:
        user_session = await session.get(UserSession, session_id)
        if not user_session or user_session.status != SessionStatus.ACTIVE:
            return

        db_user = await session.get(User, user_session.user_id)
        if not db_user:
            return

        plan = await get_user_active_plan(session, db_user.id)
        batch_size = db_user.tag_batch_size or 5
        user_tag_mode = db_user.tag_mode or "standard"
        user_words = get_user_tag_words(db_user.tag_words)
        custom_text = _extract_custom_text(text)

        tag_job = TagJob(
            chat_id=chat_id,
            chat_title=message.chat.title or "",
            triggered_by=from_user_id,
            session_id=user_session.id,
            status=TagJobStatus.QUEUED,
            batch_size=batch_size,
            jitter_min=2.0,
            jitter_max=4.0,
            custom_text=custom_text,
            tag_mode=user_tag_mode,
            words_list=serialize_words(user_words),
        )
        session.add(tag_job)
        await session.flush()
        _active_userbot_jobs[chat_id] = {
            "job_id": tag_job.id,
            "session_id": user_session.id,
            "user_telegram_id": db_user.telegram_id,
            "triggered_by": from_user_id,
        }
        job_id = tag_job.id
        user_tg_id = db_user.telegram_id

    custom_info = ""
    if custom_text:
        custom_info = f"{PE_CHAT} Xabar: <b>\"{html.escape(custom_text)}\"</b>\n\n"

    mode_title = f"{PE_DICE} Turli so'zlar" if user_tag_mode == "words" else f"{PE_BULLET} Oddiy"

    pm_header = (
        f"{PE_TAG} <b>Guruhda metka jarayoni boshlandi!</b>\n\n"
        f"{PE_USERS} Guruh: <b>{html.escape(message.chat.title or '')}</b>\n"
        f"{custom_info}"
        f"{PE_HOURGLASS} A'zolar ro'yxati yuklanmoqda...\n"
        f"{PE_CHART} Uslub: <b>{mode_title}</b> ({batch_size} talik) | Tarif: <b>{plan.title()}</b>\n\n"
        f"{PE_STOP} Guruhda to'xtatish uchun: <b>stop</b> yoki <b>/tagstop</b> deb yozing."
    )

    # Guruhga ortiqcha ma'lumot yubormasdan, FAKAT foydalanuvchining bot shaxsiyiga PM yuboriladi!
    asyncio.create_task(_send_pm_to_user(user_tg_id, pm_header))

    asyncio.create_task(
        _run_userbot_tag_background(client, job_id, chat_id, user_tg_id)
    )


async def _run_userbot_tag_background(client: Client, job_id: int, chat_id: int, user_tg_id: int) -> None:
    """Fonda metkani bajarish va bot shaxsiyiga yakuniy xabar berish."""
    start_time = time.monotonic()
    try:
        async with async_session_factory() as session:
            job = await session.get(TagJob, job_id)
            if not job:
                return

            success, detail_msg = await run_tag_job(client, job, session)
            await session.commit()

            elapsed = round(time.monotonic() - start_time, 1)

            if job.status == TagJobStatus.COMPLETED:
                result_text = (
                    f"{PE_CHECK} <b>Guruhdagi metka yakunlandi!</b>\n\n"
                    f"{PE_USERS} Guruh: <b>{html.escape(job.chat_title)}</b>\n"
                    f"{PE_USERS} Tag qilingan: <b>{job.tagged_count}/{job.total_members}</b>\n"
                    f"{PE_CLOCK} Sarflangan vaqt: <b>{elapsed}s</b>\n\n"
                    f"{PE_BROOM} Xabarlar 10 daqiqadan so'ng avtomatik tozalanadi."
                )
            elif job.status == TagJobStatus.CANCELLED:
                result_text = (
                    f"{PE_STOP} <b>Guruhdagi metka to'xtatildi!</b>\n\n"
                    f"{PE_USERS} Guruh: <b>{html.escape(job.chat_title)}</b>\n"
                    f"{PE_USERS} Tag qilingan: <b>{job.tagged_count}/{job.total_members}</b>\n"
                    f"{PE_CLOCK} Sarflangan vaqt: <b>{elapsed}s</b>"
                )
            else:
                result_text = (
                    f"{PE_CROSS} <b>Guruhdagi metkada to'xtalish:</b>\n"
                    f"Guruh: <b>{html.escape(job.chat_title)}</b>\n"
                    f"{detail_msg}\n\n"
                    f"{PE_USERS} Tag qilingan: <b>{job.tagged_count}/{job.total_members}</b>"
                )

            await _send_pm_to_user(user_tg_id, result_text)
    except Exception as e:
        logger.error(f"Userbot tag background xatoligi: {e}")
    finally:
        _active_userbot_jobs.pop(chat_id, None)


async def register_session_listener(session_id: int, encrypted_session: str) -> Optional[Client]:
    """Bitta sessiya uchun fon tinglovchi (listener) yaratadi."""
    if session_id in _listener_clients:
        existing = _listener_clients[session_id]
        if existing.is_connected:
            return existing

    session_string = decrypt_session(encrypted_session)
    if not session_string:
        return None

    try:
        client = Client(
            name=f"listener_{session_id}",
            api_id=settings.api_id,
            api_hash=settings.api_hash,
            session_string=session_string,
            in_memory=True,
            no_updates=False,
        )
        setattr(client, "_session_id", session_id)

        # Guruh xabarlari uchun handler ulash
        client.add_handler(
            MessageHandler(_on_group_message, filters.group & filters.text)
        )

        await client.start()

        # Peer keshini to'ldirish (Pyrogram update resolver xatolarini oldini oladi)
        try:
            async for _ in client.get_dialogs(limit=100):
                pass
        except Exception:
            pass

        logger.info(f"🎧 Userbot listener faollashdi: session_id={session_id}")
        _listener_clients[session_id] = client
        return client
    except Exception as e:
        logger.error(f"Listener ishga tushirishda xatolik (session {session_id}): {e}")
        return None


async def unregister_session_listener(session_id: int) -> None:
    """Listenerni to'xtatish."""
    client = _listener_clients.pop(session_id, None)
    if client and client.is_connected:
        try:
            await client.stop()
        except Exception:
            pass


async def start_all_session_listeners() -> None:
    """Bot ishga tushganda barcha faol hisoblar uchun tinglovchilarni yoqish."""
    async with async_session_factory() as session:
        stmt = select(UserSession).where(UserSession.status == SessionStatus.ACTIVE)
        result = await session.execute(stmt)
        sessions = result.scalars().all()

        for s in sessions:
            try:
                await register_session_listener(s.id, s.session_string)
            except Exception as e:
                logger.error(f"Session {s.id} listener xatoligi: {e}")


async def stop_all_session_listeners() -> None:
    """Barcha listenerlarni to'xtatish (shutdown)."""
    for sid in list(_listener_clients.keys()):
        await unregister_session_listener(sid)
