# ============================================================
#  app/db/seeder.py — Boshlang'ich sozlamalarni bazaga yozish
# ============================================================
"""
Bot birinchi marta ishga tushganda bazaga boshlang'ich 
sozlamalar va shablon matnlarni avtomatik yozadi.
"""
from __future__ import annotations

from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.settings import BotSettings


async def seed_default_settings(session: AsyncSession) -> None:
    """Boshlang'ich sozlamalarni bazaga yozadi."""
    default_settings = [
        {
            "key": "welcome_text",
            "category": "text",
            "description": "Bot ishga tushganda salomlashish xabari",
            "value": (
                "🚀 <b>SaaS Tag Bot</b>'ga xush kelibsiz!\n\n"
                "📌 Bu bot orqali siz:\n"
                "├ 🔗 Telegram hisobingizni ulashingiz\n"
                "├ 🏷️ Guruhlarda ultra tez tag qilishingiz\n"
                "├ 🕐 Profilingizga chiroyli soat qo'yishingiz\n"
                "├ 📣 Bio reklamadan foydalanishingiz\n"
                "└ ⭐ Premium funksiyalarga ega bo'lishingiz mumkin!\n\n"
                "👇 Quyidagi menyudan boshlang:"
            ),
        },
        {
            "key": "help_text",
            "category": "text",
            "description": "Yordam bo'limi matni",
            "value": (
                "ℹ️ <b>Yordam</b>\n\n"
                "📌 <b>Hisob ulash</b> — Telegram hisobingizni bot'ga ulang\n"
                "📌 <b>Tag qilish</b> — Guruhda \"start_text\" yozing\n"
                "📌 <b>Profil soati</b> — Familiyangiz yonida vaqt ko'rsating\n"
                "📌 <b>Bio reklama</b> — Bio'ngizga reklama qo'ying\n\n"
                "⭐ <b>Tariflar:</b>\n"
                "├ 🆓 Basic — Bepul (cheklovli)\n"
                "├ ⭐ Pro — 15 Stars/hafta (5 shrift)\n"
                "└ 👑 Ultimate — 30 Stars/hafta (15 shrift)\n\n"
                "❓ Savol bo'lsa: @admin_username"
            ),
        },
        {
            "key": "tag_start_word",
            "category": "system",
            "description": "Metkani ishga tushiruvchi so'z",
            "value": "start_text",
        },
        {
            "key": "bio_ad_template",
            "category": "system",
            "description": "Bio reklama shablon matni",
            "value": "@{bot_username} yordamida qo'yildi (qoldi: {days} kun)",
        },
    ]

    try:
        # Har bir sozlamani tekshirish, yo'q bo'lsa yozish
        added_count = 0
        for item in default_settings:
            stmt = select(BotSettings).where(BotSettings.key == item["key"])
            result = await session.execute(stmt)
            exists = result.scalar_one_or_none()

            if not exists:
                setting = BotSettings(
                    key=item["key"],
                    category=item["category"],
                    description=item["description"],
                    value=item["value"],
                )
                session.add(setting)
                added_count += 1

        if added_count > 0:
            await session.flush()
            logger.info(f"🌱 Seeder: {added_count} ta standart sozlama bazaga qo'shildi")
    except Exception as e:
        logger.error(f"❌ Seeder xatoligi: {e}")
