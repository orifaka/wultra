# ============================================================
#  app/userbot/tag_engine.py — Ultra tez metka dvigatel
# ============================================================
"""
Guruh a'zolarini tezkor tag qilish dvigatel.
Anti-spam: JITTER (tasodifiy kechikish) bilan batch_size tadan mention.
Xabar ID'lari TaggedMessage jadvalida saqlanadi (auto-cleanup uchun).

To'xtatish (cancel) uchun global _cancel_flags dict'i ishlatiladi.
"""
from __future__ import annotations

import asyncio
import html
import random
from datetime import datetime, timedelta, timezone

from loguru import logger
from pyrogram import Client
from pyrogram.errors import (
    FloodWait,
    ChatAdminRequired,
    UserBannedInChannel,
    ChannelPrivate,
    PeerIdInvalid,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.tag_job import TagJob, TagJobStatus
from app.db.models.tagged_message import TaggedMessage

# Faol tag joblarni to'xtatish uchun flag'lar: {job_id: True}
_cancel_flags: dict[int, bool] = {}


def request_cancel(job_id: int) -> None:
    """Tag jobni to'xtatish uchun flag qo'yadi."""
    _cancel_flags[job_id] = True


def is_cancelled(job_id: int) -> bool:
    """Job bekor qilinganmi tekshiradi."""
    return _cancel_flags.get(job_id, False)


def clear_cancel(job_id: int) -> None:
    """Flag'ni tozalaydi."""
    _cancel_flags.pop(job_id, None)


async def run_tag_job(
    client: Client,
    job: TagJob,
    session: AsyncSession,
) -> tuple[bool, str]:
    """
    Metka vazifasini bajaradi.

    Returns:
        (success, message) — Natija va xabar matni
    """
    job.status = TagJobStatus.RUNNING
    job.started_at = datetime.now(timezone.utc)
    await session.flush()

    try:
        # ── 1. Peer keshini to'ldirish ────────────────────────
        try:
            async for _ in client.get_dialogs(limit=50):
                pass
        except Exception:
            pass

        # ── 2. Guruh a'zolarini olish ─────────────────────────
        members = []
        try:
            async for member in client.get_chat_members(job.chat_id):
                user = member.user
                if user and not user.is_bot and not user.is_deleted:
                    members.append(user)
        except (ChannelPrivate, ChatAdminRequired) as e:
            err_msg = "Ulangan hisobingiz bu guruhda mavjud emas yoki a'zolar ro'yxatini ko'rishga ruxsati yo'q!"
            logger.error(f"❌ Guruh a'zolarini olishda huquq xatosi: {e}")
            job.status = TagJobStatus.FAILED
            job.completed_at = datetime.now(timezone.utc)
            await session.flush()
            return False, err_msg
        except PeerIdInvalid as e:
            err_msg = "Guruh ID topilmadi. Ulangan hisobingiz ushbu guruhda ekanligini tekshiring."
            logger.error(f"❌ PeerIdInvalid: {e}")
            job.status = TagJobStatus.FAILED
            job.completed_at = datetime.now(timezone.utc)
            await session.flush()
            return False, err_msg
        except Exception as e:
            logger.error(f"❌ A'zolar olishda xatolik: {e}")
            job.status = TagJobStatus.FAILED
            job.completed_at = datetime.now(timezone.utc)
            await session.flush()
            return False, f"A'zolar ro'yxatini olib bo'lmadi: {e}"

        job.total_members = len(members)
        await session.flush()

        if not members:
            job.status = TagJobStatus.COMPLETED
            job.completed_at = datetime.now(timezone.utc)
            await session.flush()
            return True, "Guruhda tag qilinadigan foydalanuvchilar topilmadi."

        logger.info(
            f"🏷️ Tag boshlandi: chat={job.chat_id}, "
            f"a'zolar={len(members)}, batch={job.batch_size}"
        )

        # ── 3. Batch bo'lib tag qilish ────────────────────────
        for i in range(0, len(members), job.batch_size):
            # Cancel tekshiruvi
            if is_cancelled(job.id):
                job.status = TagJobStatus.CANCELLED
                job.completed_at = datetime.now(timezone.utc)
                await session.flush()
                clear_cancel(job.id)
                logger.info(f"🛑 Tag to'xtatildi: chat={job.chat_id}, tagged={job.tagged_count}")
                return True, "Tag jarayoni to'xtatildi."

        # So'zlar bazasini yuklash
        from app.services.tag_words_service import get_user_tag_words
        words = get_user_tag_words(job.words_list)
        word_idx = 0

        # ── 3. Batch bo'lib tag qilish ────────────────────────
        for i in range(0, len(members), job.batch_size):
            # Cancel tekshiruvi
            if is_cancelled(job.id):
                job.status = TagJobStatus.CANCELLED
                job.completed_at = datetime.now(timezone.utc)
                await session.flush()
                clear_cancel(job.id)
                logger.info(f"🛑 Tag to'xtatildi: chat={job.chat_id}, tagged={job.tagged_count}")
                return True, "Tag jarayoni to'xtatildi."

            batch = members[i : i + job.batch_size]

            # Mention matnini yaratish (HTML format)
            user_items = []
            for user in batch:
                if user.username:
                    mention = f"@{user.username}"
                else:
                    safe_name = html.escape(user.first_name or "Foydalanuvchi")
                    mention = f'<a href="tg://user?id={user.id}">{safe_name}</a>'

                if job.tag_mode == "words" and words:
                    curr_word = words[word_idx % len(words)]
                    word_idx += 1
                    user_items.append(f"{curr_word} {mention}")
                else:
                    user_items.append(mention)

            # Formatlash
            if job.tag_mode == "words" or job.batch_size == 1:
                mentions_str = "\n".join(user_items)
            else:
                mentions_str = " ".join(user_items)

            if job.custom_text:
                safe_custom = html.escape(job.custom_text)
                text = f"💬 <b>{safe_custom}</b>\n\n{mentions_str}"
            else:
                text = mentions_str

            try:
                from pyrogram.enums import ParseMode as PyrogramParseMode
                msg = await client.send_message(
                    chat_id=job.chat_id,
                    text=text,
                    parse_mode=PyrogramParseMode.HTML,
                )

                # Xabar IDsini saqlash (auto-cleanup uchun)
                tagged_msg = TaggedMessage(
                    message_id=msg.id,
                    chat_id=job.chat_id,
                    tag_job_id=job.id,
                    delete_after=datetime.now(timezone.utc) + timedelta(minutes=10),
                )
                session.add(tagged_msg)

                job.tagged_count += len(batch)
                await session.flush()

            except FloodWait as e:
                logger.warning(f"⏳ FloodWait: {e.value}s kutish")
                await asyncio.sleep(e.value + 1)
                continue
            except (ChatAdminRequired, UserBannedInChannel) as e:
                logger.error(f"❌ Xabar yuborishda huquq xatosi: {e}")
                job.status = TagJobStatus.FAILED
                job.completed_at = datetime.now(timezone.utc)
                await session.flush()
                return False, f"Xabar yuborishda huquq xatosi: {e}"
            except Exception as e:
                logger.error(f"❌ Xabar yuborishda xatolik: {e}")
                continue

            # Anti-spam tasodifiy kechikish
            jitter = random.uniform(job.jitter_min, job.jitter_max)
            await asyncio.sleep(jitter)

        # ── 4. Muvaffaqiyatli yakunlash ───────────────────────
        job.status = TagJobStatus.COMPLETED
        job.completed_at = datetime.now(timezone.utc)
        await session.flush()

        logger.success(
            f"✅ Tag tugadi: chat={job.chat_id}, "
            f"tagged={job.tagged_count}/{job.total_members}"
        )
        return True, "Tag jarayoni muvaffaqiyatli yakunlandi."

    except Exception as e:
        logger.error(f"❌ Tag dvigatelida kutilmagan xatolik: {e}")
        job.status = TagJobStatus.FAILED
        job.completed_at = datetime.now(timezone.utc)
        try:
            await session.flush()
        except Exception:
            pass
        return False, f"Xatolik: {e}"
    finally:
        clear_cancel(job.id)
