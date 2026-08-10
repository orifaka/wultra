# ============================================================
#  app/handlers/start.py — /start komandasi va bosh menyu
# ============================================================
"""
Foydalanuvchi bot'ga shaxsiy xabarda (PM) kirganida
chiroyli salomlashish xabari va bosh menyu ko'rsatadi.
Guruhlardagi /start esa tagging handler tomonidan ushlanadi.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.keyboards.main_kb import main_menu_kb
from app.services.user_service import get_all_sessions, get_user_active_plan

router = Router(name="start")


from app.utils.emojis import (
    E_ROCKET,
    E_LINK,
    E_TAG,
    E_CLOCK,
    E_SPEAKER,
    E_STAR,
    E_HOME,
    E_GIFT,
    E_INFO,
    E_GEAR,
    E_CROWN,
    E_PIN,
    E_GLOBE,
    E_CHECK,
)

# ── Salomlashish matni ────────────────────────────────────────
WELCOME_TEXT = f"""
{E_ROCKET} <b>SaaS Tag Bot</b>'ga xush kelibsiz!

{E_PIN} Bu bot orqali siz:
├ {E_LINK} Telegram hisobingizni ulashingiz
├ {E_TAG} Guruhlarda ultra tez tag qilishingiz
├ {E_CLOCK} Profilingizga chiroyli soat qo'yishingiz
├ {E_SPEAKER} Bio reklamadan foydalanishingiz
└ {E_STAR} Premium funksiyalarga ega bo'lishingiz mumkin!

👇 Quyidagi menyudan boshlang:
"""

MENU_TEXT = f"""
{E_HOME} <b>Bosh menyu</b>

Kerakli bo'limni tanlang 👇
"""


from aiogram.filters import CommandStart, CommandObject
from app.config import settings
from app.services.required_channel_service import (
    get_active_required_channels,
    check_user_subscription,
)
from app.keyboards.sub_check_kb import force_sub_kb


@router.message(CommandStart(), F.chat.type == "private")
async def cmd_start(message: Message, command: CommandObject, session: AsyncSession, db_user: User) -> None:
    """Faqat shaxsiy chatda ``/start`` — salomlashish va bosh menyu."""
    # Referal parametrini tekshirish
    if command.args and not db_user.referred_by:
        arg = command.args.strip()
        ref_id_str = arg.replace("ref_", "")
        if ref_id_str.isdigit():
            ref_id = int(ref_id_str)
            if ref_id != message.from_user.id:
                db_user.referred_by = ref_id
                db_user.start_payload = arg
                await session.flush()

    # Majburiy kanal a'zoligini tekshirish (Adminlar uchun tekshirilmaydi)
    if message.from_user.id not in settings.admin_ids:
        channels = await get_active_required_channels(session)
        if channels:
            is_sub, unsub = await check_user_subscription(message.bot, message.from_user.id, channels)
            if not is_sub:
                sub_text = (
                    f"{E_SPEAKER} <b>Botdan foydalanish uchun kanallarimizga a'zo bo'ling!</b>\n\n"
                    f"{E_PIN} Quyidagi homiy kanallarga obuna bo'ling va "
                    f"<b>«Obunani tekshirish»</b> tugmasini bosing 👇"
                )
                await message.answer(sub_text, reply_markup=force_sub_kb(unsub))
                return

    sessions = await get_all_sessions(session, db_user.id)
    plan = await get_user_active_plan(session, db_user.id)
    has_session = len(sessions) > 0

    await message.answer(
        WELCOME_TEXT,
        reply_markup=main_menu_kb(has_session=has_session, plan=plan),
    )


@router.callback_query(F.data == "check_subscription")
async def check_user_subscription_callback(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Majburiy obunani tekshirish tugmasi."""
    channels = await get_active_required_channels(session)
    is_sub, unsub = await check_user_subscription(callback.bot, callback.from_user.id, channels)

    if is_sub:
        await callback.answer(f"{E_CHECK} Obuna tasdiqlandi!", show_alert=False)

        sessions = await get_all_sessions(session, db_user.id)
        plan = await get_user_active_plan(session, db_user.id)
        has_session = len(sessions) > 0

        await callback.message.edit_text(
            WELCOME_TEXT,
            reply_markup=main_menu_kb(has_session=has_session, plan=plan),
        )
    else:
        await callback.answer(
            "❌ Siz hali kanalga obuna bo'lmadingiz. Iltimos, avval kanallarga a'zo bo'ling!",
            show_alert=True,
        )
        try:
            sub_text = (
                f"{E_SPEAKER} <b>Botdan foydalanish uchun kanallarimizga a'zo bo'ling!</b>\n\n"
                f"{E_PIN} Quyidagi homiy kanallarga obuna bo'ling va "
                f"<b>«Obunani tekshirish»</b> tugmasini bosing 👇"
            )
            await callback.message.edit_text(sub_text, reply_markup=force_sub_kb(unsub))
        except Exception:
            pass


@router.callback_query(F.data == "back_main")
async def back_to_main(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Bosh menyuga qaytish."""
    # Majburiy kanal a'zoligini tekshirish
    if callback.from_user.id not in settings.admin_ids:
        channels = await get_active_required_channels(session)
        if channels:
            is_sub, unsub = await check_user_subscription(callback.bot, callback.from_user.id, channels)
            if not is_sub:
                sub_text = (
                    f"{E_SPEAKER} <b>Botdan foydalanish uchun kanallarimizga a'zo bo'ling!</b>\n\n"
                    f"{E_PIN} Quyidagi homiy kanallarga obuna bo'ling va "
                    f"<b>«Obunani tekshirish»</b> tugmasini bosing 👇"
                )
                await callback.message.edit_text(sub_text, reply_markup=force_sub_kb(unsub))
                await callback.answer()
                return

    sessions = await get_all_sessions(session, db_user.id)
    plan = await get_user_active_plan(session, db_user.id)
    has_session = len(sessions) > 0

    await callback.message.edit_text(
        MENU_TEXT,
        reply_markup=main_menu_kb(has_session=has_session, plan=plan),
    )
    await callback.answer()


@router.callback_query(F.data == "help")
async def show_help(callback: CallbackQuery) -> None:
    """Yordam bo'limi."""
    help_text = f"""
{E_INFO} <b>Yordam va Qo'llanma</b>

├ {E_LINK} <b>Hisob ulash</b> — Telegram hisobingizni bot'ga ulang
├ {E_TAG} <b>Tag qilish</b> — Guruhda <b>start</b> yoki <b>/tag</b> yozing
├ {E_CLOCK} <b>Profil soati</b> — Familiyangiz yonida jonli soat
├ {E_SPEAKER} <b>Bio reklama</b> — Profil bio'ngizga avtomatik reklama
└ {E_GIFT} <b>Referal tizimi</b> — Do'stlarni chaqirib bepul Pro/Ultimate oling

{E_STAR} <b>Tariflar:</b>
├ 🆓 Basic — Bepul (5 tadan tag)
├ {E_STAR} Pro — 15 Stars/hafta (7 tadan tag + maxsus shriftlar)
└ {E_CROWN} Ultimate — 30 Stars/hafta (10 tadan tag + barcha shriftlar)
"""
    from app.keyboards.common_kb import back_kb
    await callback.message.edit_text(help_text, reply_markup=back_kb())
    await callback.answer()


@router.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery) -> None:
    """Sozlamalar bo'limi."""
    text = f"""
{E_GEAR} <b>Bot Sozlamalari</b>

Quyidagi bo'limlardan birini tanlang:
├ {E_TAG} <b>Metka sozlamalari</b> — Tag uslubi, batch soni va so'zlar bazasi
├ {E_GLOBE} <b>Til:</b> O'zbekcha
└ {E_CLOCK} <b>Vaqt zonasi:</b> Asia/Tashkent
"""
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from app.utils.emojis import ID_TAG, ID_HOME
    builder = InlineKeyboardBuilder()
    builder.button(text="Metka sozlamalari", callback_data="tag_settings", icon_custom_emoji_id=ID_TAG)
    builder.button(text="Bosh menyu", callback_data="back_main", icon_custom_emoji_id=ID_HOME)
    builder.adjust(1, 1)

    await callback.message.edit_text(text, reply_markup=builder.as_markup())
    await callback.answer()


@router.callback_query(F.data == "cancel")
async def cancel_action(callback: CallbackQuery) -> None:
    """Istalgan amalni bekor qilish."""
    from app.utils.emojis import E_CROSS
    await callback.message.edit_text(f"{E_CROSS} Amal bekor qilindi.")
    await callback.answer()
