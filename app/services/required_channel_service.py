# ============================================================
#  app/services/required_channel_service.py — Majburiy obuna xizmati
# ============================================================
"""
Majburiy obuna kanallarini olish, tekshirish va boshqarish xizmati.
"""
from __future__ import annotations

from typing import List, Tuple
from aiogram import Bot
from aiogram.enums import ChatMemberStatus
from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.required_channel import RequiredChannel


async def get_active_required_channels(session: AsyncSession) -> List[RequiredChannel]:
    """Barcha faol majburiy kanallarni qaytaradi."""
    stmt = (
        select(RequiredChannel)
        .where(RequiredChannel.is_active == True)
        .order_by(RequiredChannel.id.asc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def check_user_subscription(
    bot: Bot,
    user_id: int,
    channels: List[RequiredChannel],
) -> Tuple[bool, List[RequiredChannel]]:
    """
    Foydalanuvchi barcha kanallarga a'zo bo'lganmi tekshiradi.

    Returns:
        (is_all_subscribed, unsubscribed_channels_list)
    """
    if not channels:
        return True, []

    unsubscribed: List[RequiredChannel] = []

    for channel in channels:
        try:
            member = await bot.get_chat_member(chat_id=channel.channel_id, user_id=user_id)
            if member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.KICKED):
                unsubscribed.append(channel)
        except Exception as e:
            logger.debug(f"Kanal obuna tekshirishda xatolik ({channel.channel_id}): {e}")
            unsubscribed.append(channel)

    return len(unsubscribed) == 0, unsubscribed


async def add_required_channel(
    session: AsyncSession,
    channel_id: str,
    title: str,
    invite_link: str,
) -> RequiredChannel:
    """Yangi majburiy kanal qo'shish."""
    # Mavjud bo'lsa yangilash, bo'lmasa yaratish
    stmt = select(RequiredChannel).where(RequiredChannel.channel_id == channel_id)
    result = await session.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        existing.title = title
        existing.invite_link = invite_link
        existing.is_active = True
        await session.flush()
        return existing

    new_channel = RequiredChannel(
        channel_id=channel_id,
        title=title,
        invite_link=invite_link,
        is_active=True,
    )
    session.add(new_channel)
    await session.flush()
    return new_channel


async def delete_required_channel(
    session: AsyncSession,
    channel_pk: int,
) -> bool:
    """Kanalni bazadan o'chirish."""
    channel = await session.get(RequiredChannel, channel_pk)
    if channel:
        await session.delete(channel)
        await session.flush()
        return True
    return False
