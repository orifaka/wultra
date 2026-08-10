# ============================================================
#  main.py — Bot'ning asosiy ishga tushirish nuqtasi
# ============================================================
"""
SaaS Telegram Bot — Entry Point.

Quyidagilarni ishga tushiradi:
  1. SQLite ulanishini sozlash va jadvallarni yaratish
  2. Middleware'larni ro'yxatdan o'tkazish
  3. Handler'larni ulash
  4. APScheduler — rejalashtirilgan vazifalarni boshlash
  5. Aiogram Bot + Dispatcher — ultra tezkor DNS resolver bilan ishga tushirish

Ishlatilishi::

    python main.py
"""
from __future__ import annotations

import asyncio
import sys

import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from loguru import logger

from app.config import settings
from app.db import async_engine, Base


class TelegramResolver(aiohttp.DefaultResolver):
    """
    api.telegram.org uchun to'g'ridan-to'g'ri ishlaydigan IP manzillarni qaytaradi.
    Bu provayderlar yoki DNS blokirovkalarida ham botning uzluksiz ishlashini ta'minlaydi.
    """

    async def resolve(self, host: str, port: int = 0, family: int = 0):
        if host == "api.telegram.org":
            return [
                {
                    "hostname": host,
                    "host": "149.154.167.99",
                    "port": port or 443,
                    "family": 2,
                    "proto": 0,
                    "flags": 0,
                },
                {
                    "hostname": host,
                    "host": "149.154.167.220",
                    "port": port or 443,
                    "family": 2,
                    "proto": 0,
                    "flags": 0,
                },
                {
                    "hostname": host,
                    "host": "149.154.166.110",
                    "port": port or 443,
                    "family": 2,
                    "proto": 0,
                    "flags": 0,
                },
            ]
        return await super().resolve(host, port, family)


# ── Loguru konfiguratsiyasi ───────────────────────────────────
logger.remove()
logger.add(
    sys.stderr,
    level="INFO",
    format=(
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> — "
        "<level>{message}</level>"
    ),
)
logger.add(
    "logs/bot_{time:YYYY-MM-DD}.log",
    level="DEBUG",
    rotation="00:00",
    retention="30 days",
    compression="zip",
    encoding="utf-8",
)


async def main() -> None:
    """Barcha komponentlarni ishga tushiradi."""

    # ══════════════════════════════════════════════════════════
    #  1. MA'LUMOTLAR BAZASI
    # ══════════════════════════════════════════════════════════
    logger.info("📦 Ma'lumotlar bazasi jadvallari tekshirilmoqda...")
    import app.db.models  # noqa: F401

    db_ready = False
    try:
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.success("✅ Ma'lumotlar bazasi tayyor!")
        db_ready = True

        # Boshlang'ich sozlamalarni yozish
        from app.db.seeder import seed_default_settings
        from app.db.session import async_session_factory

        async with async_session_factory() as session:
            await seed_default_settings(session)
            await session.commit()
    except Exception as e:
        logger.warning(f"⚠️ Ma'lumotlar bazasi sozlamasida xatolik: {e}")

    # ══════════════════════════════════════════════════════════
    #  2. BOT VA DISPATCHER (Ultra tez ulanish)
    # ══════════════════════════════════════════════════════════
    if settings.bot_api_proxy:
        bot_session = AiohttpSession(proxy=settings.bot_api_proxy)
        logger.info(f"🌐 Proxy ishlatilmoqda: {settings.bot_api_proxy}")
    else:
        bot_session = AiohttpSession()
        bot_session._connector_type = aiohttp.TCPConnector
        bot_session._connector_init = {
            "resolver": TelegramResolver(),
            "ttl_dns_cache": 300,
        }

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        session=bot_session,
    )
    dp = Dispatcher(storage=MemoryStorage())

    # ══════════════════════════════════════════════════════════
    #  3. MIDDLEWARE'LAR
    # ══════════════════════════════════════════════════════════
    from app.middlewares.db_middleware import DbSessionMiddleware
    from app.middlewares.user_middleware import UserMiddleware
    from app.middlewares.throttle_middleware import ThrottleMiddleware

    # Logging middleware — barcha kelayotgan xabarlarni logga yozadi
    @dp.message.outer_middleware()
    async def log_messages_middleware(handler, event, data):
        chat_title = getattr(event.chat, 'title', '') or getattr(event.chat, 'first_name', '')
        logger.info(f"📨 Kelgan xabar: chat='{chat_title}' (id={event.chat.id}, type={event.chat.type}) | from='{event.from_user.first_name}' (@{event.from_user.username}, id={event.from_user.id}) | text='{event.text}'")
        return await handler(event, data)

    dp.message.middleware(DbSessionMiddleware())
    dp.callback_query.middleware(DbSessionMiddleware())
    dp.pre_checkout_query.middleware(DbSessionMiddleware())

    dp.message.middleware(UserMiddleware())
    dp.callback_query.middleware(UserMiddleware())

    throttle = ThrottleMiddleware()
    dp.message.middleware(throttle)

    logger.info("🔌 Middleware'lar ulandi (DB + User + Logging + In-Memory Throttle)")

    # ══════════════════════════════════════════════════════════
    #  4. HANDLER'LAR (Router'lar)
    # ══════════════════════════════════════════════════════════
    from app.handlers.start import router as start_router
    from app.handlers.account import router as account_router
    from app.handlers.subscription import router as subscription_router
    from app.handlers.referral import router as referral_router
    from app.handlers.tagging import router as tagging_router
    from app.handlers.tag_settings import router as tag_settings_router
    from app.handlers.profile_clock import router as clock_router
    from app.handlers.bio_ad import router as bio_ad_router
    from app.handlers.admin import router as admin_router

    dp.include_router(start_router)        # /start, menyu, yordam
    dp.include_router(account_router)      # Hisob ulash FSM
    dp.include_router(subscription_router) # Obuna + Stars to'lov
    dp.include_router(referral_router)     # Bepul Premium / Referal dasturi
    dp.include_router(tagging_router)      # Guruhda /tag, start, /tagstop, stop
    dp.include_router(tag_settings_router) # Metka uslubi va so'zlari sozlamalari
    dp.include_router(clock_router)        # Profil soati
    dp.include_router(bio_ad_router)       # Bio reklama
    dp.include_router(admin_router)        # Admin panel

    logger.info("📡 9 ta handler router ulandi")

    # ══════════════════════════════════════════════════════════
    #  5. APSCHEDULER & USERBOT LISTENERS
    # ══════════════════════════════════════════════════════════
    if db_ready:
        from app.tasks.scheduler import setup_scheduler
        from app.userbot.userbot_listener import start_all_session_listeners, stop_all_session_listeners

        scheduler = setup_scheduler()
        scheduler.start()
        logger.info("⏰ APScheduler ishga tushdi (4 ta vazifa)")

        # Ulangan hisoblar uchun avtonom guruh tinglovchilarni fonda yoqish
        asyncio.create_task(start_all_session_listeners())
    else:
        scheduler = None
        logger.warning("⚠️ APScheduler o'chirilgan (DB mavjud emas)")

    # ══════════════════════════════════════════════════════════
    #  6. BOTNI ISHGA TUSHIRISH
    # ══════════════════════════════════════════════════════════
    bot_info = await bot.get_me()
    logger.info(f"🚀 Bot @{bot_info.username} ishga tushdi!")
    logger.info(f"👑 Admin ID'lar: {settings.admin_ids}")

    try:
        await dp.start_polling(
            bot,
            allowed_updates=[
                "message",
                "callback_query",
                "inline_query",
                "pre_checkout_query",
                "successful_payment",
                "chat_member",
            ],
        )
    finally:
        # ── Graceful Shutdown ─────────────────────────────────
        logger.info("🛑 Bot to'xtatilmoqda...")

        if scheduler:
            scheduler.shutdown(wait=False)

        if db_ready:
            try:
                from app.userbot.userbot_listener import stop_all_session_listeners
                await stop_all_session_listeners()
            except Exception:
                pass

        from app.userbot.client_manager import disconnect_all

        await disconnect_all()

        await bot.session.close()
        await async_engine.dispose()

        logger.info("👋 Bot muvaffaqiyatli to'xtadi!")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("⌨️  Ctrl+C — bot to'xtatildi")
