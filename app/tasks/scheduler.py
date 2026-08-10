# ============================================================
#  app/tasks/scheduler.py — APScheduler markaziy sozlash
# ============================================================
"""
Barcha rejalashtirilgan vazifalarni bitta joyda boshqaradi.
APScheduler — AsyncIOScheduler orqali cron-like joblar.
"""
from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger

from app.tasks.cleanup import cleanup_tagged_messages
from app.tasks.bio_timer import process_bio_ads
from app.tasks.clock_updater import update_all_clocks
from app.tasks.subscription_checker import check_expired_subscriptions

# Global scheduler instance
scheduler = AsyncIOScheduler()


def setup_scheduler() -> AsyncIOScheduler:
    """Barcha vazifalarni ro'yxatga oladi va schedulerni qaytaradi."""

    # ── Har 2 daqiqada: o'chirilishi kerak bo'lgan tag xabarlarni tozalash
    scheduler.add_job(
        cleanup_tagged_messages,
        "interval",
        minutes=2,
        id="cleanup_tagged_messages",
        name="🧹 Tag xabarlarni tozalash",
        replace_existing=True,
    )

    # ── Har kuni 00:05 da: Bio reklama taymerini kamaytirish
    scheduler.add_job(
        process_bio_ads,
        "cron",
        hour=0,
        minute=5,
        id="process_bio_ads",
        name="📣 Bio reklama taymer",
        replace_existing=True,
    )

    # ── Har daqiqada: Profil soatini yangilash
    scheduler.add_job(
        update_all_clocks,
        "interval",
        minutes=1,
        id="update_all_clocks",
        name="🕐 Profil soati yangilash",
        replace_existing=True,
    )

    # ── Har soatda: Obuna muddatini tekshirish
    scheduler.add_job(
        check_expired_subscriptions,
        "interval",
        hours=1,
        id="check_expired_subscriptions",
        name="⭐ Obuna muddat tekshiruvi",
        replace_existing=True,
    )

    logger.info("⏰ APScheduler: 4 ta vazifa ro'yxatga olindi")
    return scheduler
