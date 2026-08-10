# ============================================================
#  app/handlers/tagging.py — Guruhda tag qilish handler
# ============================================================
"""
Guruhda tag (metka) jarayonini boshqaradi:
  • /tag, /start, start, metka → tag boshlaydi
  • /tagstop, /stop, stop, to'xtat → to'xtatadi va info beradi
"""
from __future__ import annotations

import asyncio
import time

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models.user import User
from app.db.models.tag_job import TagJob, TagJobStatus
from app.services.user_service import get_active_sessions, get_user_active_plan
from app.services.tag_words_service import get_user_tag_words, serialize_words
from app.userbot.client_manager import get_client
from app.userbot.tag_engine import run_tag_job, request_cancel
from app.utils.emojis import (
    E_TAG,
    E_CHAT,
    E_HOURGLASS,
    E_CHART,
    E_DICE,
    E_BULLET,
    E_STOP,
    E_CHECK,
    E_USERS,
    E_BROOM,
    E_CROSS,
    E_WARNING,
    E_INFO,
    E_CLOCK,
    E_REFRESH,
)

router = Router(name="tagging")

# Faol tag joblarni kuzatish: {chat_id: tag_job_id}
_active_jobs: dict[int, int] = {}

# Start trigger so'zlari
START_WORDS = {"start", "tag", "metka", "boshla", "/start", "/tag", "/metka"}
# Stop trigger so'zlari
STOP_WORDS = {"stop", "to'xtat", "toxtat", "/stop", "/tagstop", "/metkastop"}


def _is_start_msg(text: str | None) -> bool:
    if not text:
        return False
    clean = text.strip().lower()
    first_part = clean.split()[0]
    if "@" in first_part:
        cmd, bot_name = first_part.split("@", 1)
        if bot_name != settings.bot_username.lower():
            return False
        return cmd in {"/start", "/tag", "/metka"}
    return first_part in {"start", "tag", "metka", "boshla", "/start", "/tag", "/metka"}


def _is_stop_msg(text: str | None) -> bool:
    if not text:
        return False
    clean = text.strip().lower()
    first_part = clean.split()[0]
    if "@" in first_part:
        cmd, bot_name = first_part.split("@", 1)
        if bot_name != settings.bot_username.lower():
            return False
        return cmd in {"/stop", "/tagstop", "/metkastop"}
    return first_part in {"stop", "to'xtat", "toxtat", "/stop", "/tagstop", "/metkastop"}


def extract_custom_text(raw_text: str | None) -> str:
    """
    Xabardan komandani olib tashlab, qolgan maxsus matnni ajratadi.
    Misollar:
      /tag "Hammaga salom" -> Hammaga salom
      /tag Yig'ilish soat 20:00 da -> Yig'ilish soat 20:00 da
      start "Muhim yangilik" -> Muhim yangilik
      metka -> ""
    """
    if not raw_text:
        return ""
    text = raw_text.strip()
    parts = text.split(maxsplit=1)
    if len(parts) > 1:
        custom = parts[1].strip()
        # Qo'shtirnoq yoki bitta tirnoqni olib tashlash
        if (custom.startswith('"') and custom.endswith('"')) or (custom.startswith("'") and custom.endswith("'")):
            custom = custom[1:-1].strip()
        elif (custom.startswith('«') and custom.endswith('»')) or (custom.startswith('“') and custom.endswith('”')):
            custom = custom[1:-1].strip()
        return custom[:1000]
    return ""


# ══════════════════════════════════════════════════════════════
#  TAG BOSHLASH
# ══════════════════════════════════════════════════════════════

@router.message(Command("tag", "start", "metka"))
@router.message(F.text.func(_is_start_msg))
async def handle_start_tag(message: Message, session: AsyncSession, db_user: User) -> None:
    """Guruhda tag jarayonini boshlaydi."""
    # Faqat guruhlarda ishlaydi
    if message.chat.type not in ("group", "supergroup"):
        return

    chat_id = message.chat.id

    # Allaqachon shu guruhda tag ishlayaptimi?
    if chat_id in _active_jobs:
        try:
            await message.reply(
                f"{E_WARNING} Bu guruhda allaqachon tag jarayoni ishlayapti!\n"
                f"{E_STOP} To'xtatish uchun: <b>stop</b> yoki <b>/tagstop</b>"
            )
        except Exception:
            await message.answer(
                f"{E_WARNING} Bu guruhda allaqachon tag jarayoni ishlayapti!\n"
                f"{E_STOP} To'xtatish uchun: <b>stop</b> yoki <b>/tagstop</b>"
            )
        return

    # Foydalanuvchining ulangan sessiyasi bormi
    sessions = await get_active_sessions(session, db_user.id)
    if not sessions:
        try:
            await message.reply(
                f"{E_CROSS} <b>Ulangan hisob topilmadi!</b>\n\n"
                f"Avval bot shaxsiyiga kirib (@{settings.bot_username}) hisobingizni ulang.",
            )
        except Exception:
            pass
        return

    user_session = sessions[0]
    client = await get_client(user_session.id, user_session.session_string)
    if not client:
        try:
            await message.reply(
                f"{E_CROSS} <b>Ulangan hisob bilan bog'lanib bo'lmadi!</b>\n"
                "Iltimos, botda hisobingizni qayta ulang.",
            )
        except Exception:
            pass
        return

    # Foydalanuvchi sozlamalarini olish
    batch_size = db_user.tag_batch_size or 5
    user_tag_mode = db_user.tag_mode or "standard"
    user_words = get_user_tag_words(db_user.tag_words)

    # Tarif tekshiruvi
    plan = await get_user_active_plan(session, db_user.id)

    # Maxsus xabar matnini ajratib olish
    custom_text = extract_custom_text(message.text)

    # Tag jobni yaratish
    tag_job = TagJob(
        chat_id=chat_id,
        chat_title=message.chat.title or "",
        triggered_by=message.from_user.id,
        session_id=user_session.id,
        status=TagJobStatus.QUEUED,
        batch_size=batch_size,
        jitter_min=1.5,
        jitter_max=3.5,
        custom_text=custom_text,
        tag_mode=user_tag_mode,
        words_list=serialize_words(user_words),
    )
    session.add(tag_job)
    await session.flush()

    # Faol job sifatida saqlash
    _active_jobs[chat_id] = tag_job.id

    import html
    custom_info = ""
    if custom_text:
        custom_info = f"{E_CHAT} Xabar: <b>\"{html.escape(custom_text)}\"</b>\n\n"

    mode_title = f"{E_DICE} Turli so'zlar" if user_tag_mode == "words" else f"{E_BULLET} Oddiy"
    try:
        status_msg = await message.reply(
            f"{E_TAG} <b>Tag jarayoni boshlandi!</b>\n\n"
            f"{custom_info}"
            f"{E_HOURGLASS} A'zolar ro'yxati yuklanmoqda...\n"
            f"{E_CHART} Uslub: <b>{mode_title}</b> ({batch_size} talik) | Tarif: <b>{plan.title()}</b>\n\n"
            f"{E_STOP} To'xtatish: <b>stop</b> yoki <b>/tagstop</b>"
        )
    except Exception:
        status_msg = await message.answer(
            f"{E_TAG} <b>Tag jarayoni boshlandi!</b>\n\n"
            f"{custom_info}"
            f"{E_HOURGLASS} A'zolar ro'yxati yuklanmoqda...\n"
            f"{E_CHART} Uslub: <b>{mode_title}</b> ({batch_size} talik) | Tarif: <b>{plan.title()}</b>\n\n"
            f"{E_STOP} To'xtatish: <b>stop</b> yoki <b>/tagstop</b>"
        )

    # Fon vazifasi sifatida tag qilish
    asyncio.create_task(
        _run_tag_background(client, tag_job.id, chat_id, status_msg)
    )


async def _run_tag_background(client, job_id: int, chat_id: int, status_msg) -> None:
    """Tag jarayonini fonda bajaradi va statusni yangilaydi."""
    start_time = time.monotonic()
    try:
        from app.db.session import async_session_factory
        async with async_session_factory() as new_session:
            job = await new_session.get(TagJob, job_id)
            if not job:
                try:
                    await status_msg.edit_text(f"{E_CROSS} Tag vazifasi topilmadi!")
                except Exception:
                    pass
                return

            success, detail_msg = await run_tag_job(client, job, new_session)
            await new_session.commit()

            elapsed = round(time.monotonic() - start_time, 1)

            # Status xabarini yangilash
            if job.status == TagJobStatus.COMPLETED:
                try:
                    await status_msg.edit_text(
                        f"{E_CHECK} <b>Tag yakunlandi!</b>\n\n"
                        f"{E_USERS} Tag qilingan: <b>{job.tagged_count}/{job.total_members}</b>\n"
                        f"{E_CLOCK} Sarflangan vaqt: <b>{elapsed}s</b>\n\n"
                        f"{E_BROOM} Xabarlar 10 daqiqadan so'ng avtomatik tozalanadi."
                    )
                except Exception:
                    pass
            elif job.status == TagJobStatus.CANCELLED:
                try:
                    await status_msg.edit_text(
                        f"{E_STOP} <b>Tag to'xtatildi!</b>\n\n"
                        f"{E_USERS} Tag qilingan: <b>{job.tagged_count}/{job.total_members}</b>\n"
                        f"{E_CLOCK} Sarflangan vaqt: <b>{elapsed}s</b>"
                    )
                except Exception:
                    pass
            else:
                try:
                    await status_msg.edit_text(
                        f"{E_CROSS} <b>Tag jarayonida to'xtalish:</b>\n"
                        f"{detail_msg}\n\n"
                        f"{E_USERS} Tag qilingan: <b>{job.tagged_count}/{job.total_members}</b>"
                    )
                except Exception:
                    pass
    except Exception as e:
        logger.error(f"❌ Tag background xatoligi: {e}")
        try:
            await status_msg.edit_text(f"{E_CROSS} Xatolik: <code>{e}</code>")
        except Exception:
            pass
    finally:
        # Faol joblardan olib tashlash
        _active_jobs.pop(chat_id, None)


# ══════════════════════════════════════════════════════════════
#  TAG TO'XTATISH
# ══════════════════════════════════════════════════════════════

@router.message(Command("tagstop", "stop", "metkastop"))
@router.message(F.text.func(_is_stop_msg))
async def handle_stop_tag(message: Message, session: AsyncSession, db_user: User) -> None:
    """Guruhda tag jarayonini to'xtatadi va info beradi."""
    # Faqat guruhlarda ishlaydi
    if message.chat.type not in ("group", "supergroup"):
        return

    chat_id = message.chat.id

    # Shu guruhda faol tag bormi?
    if chat_id not in _active_jobs:
        # Oxirgi yakunlangan tag haqida info berish
        await _send_last_job_info(message, session, chat_id)
        return

    job_id = _active_jobs[chat_id]

    # Cancel flag qo'yish
    request_cancel(job_id)

    try:
        await message.reply(
            f"{E_STOP} <b>Tag to'xtatilmoqda...</b>\n\n"
            "Joriy qism yakunlangach to'xtaydi."
        )
    except Exception:
        await message.answer(
            f"{E_STOP} <b>Tag to'xtatilmoqda...</b>\n\n"
            "Joriy qism yakunlangach to'xtaydi."
        )


async def _send_last_job_info(message: Message, session: AsyncSession, chat_id: int) -> None:
    """Oxirgi tugallangan tag job info'sini ko'rsatadi."""
    try:
        stmt = (
            select(TagJob)
            .where(TagJob.chat_id == chat_id)
            .order_by(TagJob.created_at.desc())
            .limit(1)
        )
        result = await session.execute(stmt)
        last_job = result.scalar_one_or_none()

        if last_job:
            status_map = {
                TagJobStatus.COMPLETED: f"{E_CHECK} Tugallangan",
                TagJobStatus.CANCELLED: f"{E_STOP} To'xtatilgan",
                TagJobStatus.FAILED: f"{E_CROSS} Xatolik",
                TagJobStatus.QUEUED: f"{E_HOURGLASS} Navbatda",
                TagJobStatus.RUNNING: f"{E_REFRESH} Ishlamoqda",
                TagJobStatus.PAUSED: f"{E_STOP} Pauzada",
            }
            status_str = status_map.get(last_job.status, last_job.status.value)

            duration = ""
            if last_job.started_at and last_job.completed_at:
                delta = (last_job.completed_at - last_job.started_at).total_seconds()
                duration = f"\n{E_CLOCK} Sarflangan vaqt: <b>{round(delta, 1)}s</b>"

            text = (
                f"{E_CHART} <b>Oxirgi metka statistikasi:</b>\n\n"
                f"{E_CHART} Holat: <b>{status_str}</b>\n"
                f"{E_USERS} Tag qilingan: <b>{last_job.tagged_count}/{last_job.total_members}</b>"
                f"{duration}\n\n"
                f"{E_INFO} Hozir faol metka jarayoni yo'q.\n"
                f"{E_TAG} Yangi metka: <b>start</b> yoki <b>/tag</b>"
            )
            try:
                await message.reply(text)
            except Exception:
                await message.answer(text)
        else:
            text = (
                f"{E_INFO} Bu guruhda hali metka qilinmagan.\n"
                f"{E_TAG} Metka boshlash uchun: <b>start</b> yoki <b>/tag</b>"
            )
            try:
                await message.reply(text)
            except Exception:
                await message.answer(text)
    except Exception as e:
        logger.error(f"❌ Last job info xatoligi: {e}")
        text = (
            f"{E_INFO} Hozir faol tag jarayoni yo'q.\n"
            f"{E_TAG} Tag boshlash: <b>start</b> yoki <b>/tag</b>"
        )
        try:
            await message.reply(text)
        except Exception:
            await message.answer(text)
