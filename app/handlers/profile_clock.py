# ============================================================
#  app/handlers/profile_clock.py — Profil soati handler
# ============================================================
"""Profil soati yoqish, shrift tanlash, sozlamalar."""
from __future__ import annotations

from aiogram import Router, F
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.db.models.profile_clock import ProfileClock, ClockFontStyle
from app.db.models.user_session import UserSession
from app.keyboards.clock_kb import clock_menu_kb, clock_disclaimer_kb, clock_fonts_kb
from app.keyboards.common_kb import back_kb
from app.services.user_service import get_active_sessions, get_user_active_plan
from app.userbot.client_manager import get_client
from app.userbot.profile_manager import get_current_name, restore_last_name
from app.utils.unicode_fonts import get_font_preview

from app.utils.emojis import (
    E_CLOCK,
    E_CROSS,
    E_STAR,
    E_ART,
    E_GREEN,
    E_RED,
    E_CHART,
    E_INFO,
    E_WARNING,
    E_LIGHTNING,
    E_LOCK,
    E_CHECK,
)

router = Router(name="profile_clock")


@router.callback_query(F.data == "profile_clock")
async def clock_menu(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Profil soati menyu."""
    plan = await get_user_active_plan(session, db_user.id)
    if plan == "basic":
        await callback.message.edit_text(
            f"{E_CLOCK} <b>Profil soati</b>\n\n"
            f"{E_CROSS} Bu funksiya faqat <b>Pro</b> va <b>Ultimate</b> "
            f"foydalanuvchilar uchun mavjud.\n\n"
            f"{E_STAR} Premium olish uchun «Obuna» bo'limiga o'ting.",
            reply_markup=back_kb(),
        )
        await callback.answer()
        return

    clock = db_user.profile_clock
    is_enabled = clock.is_enabled if clock else False

    current_font = ""
    if clock:
        current_font = f"\n{E_ART} Shrift: {get_font_preview(clock.font_style)}"

    status_text = f"{E_GREEN} Yoqilgan" if is_enabled else f"{E_RED} O'chirilgan"
    text = (
        f"{E_CLOCK} <b>Profil soati</b>\n\n"
        f"{E_CHART} Holat: {status_text}\n"
        f"{current_font}\n\n"
        f"{E_INFO} Familiyangiz yonida Toshkent vaqti ko'rsatiladi.\n"
        f"Soat har daqiqada avtomatik yangilanadi."
    )
    await callback.message.edit_text(text, reply_markup=clock_menu_kb(is_enabled))
    await callback.answer()


@router.callback_query(F.data == "clock_enable")
async def clock_enable(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Soatni yoqish — avval disclaimer ko'rsatish."""
    clock = db_user.profile_clock
    if clock and clock.disclaimer_accepted:
        # Allaqachon qabul qilgan — to'g'ridan-to'g'ri shrift tanlash
        await _show_font_selection(callback, session, db_user)
        return

    text = (
        f"{E_WARNING} <b>MUHIM OGOHLANTIRISH</b>\n\n"
        f"Profil soati Telegram profilingizni har daqiqada yangilaydi.\n\n"
        f"{E_LIGHTNING} <b>Mumkin bo'lgan oqibatlar:</b>\n"
        f"├ Telegram akkauntingiz vaqtincha cheklanishi mumkin\n"
        f"├ «Too many requests» xatosi chiqishi mumkin\n"
        f"└ Telegram limitlariga tushish xavfi bor\n\n"
        f"❓ <b>Davom etasizmi?</b>"
    )
    await callback.message.edit_text(text, reply_markup=clock_disclaimer_kb())
    await callback.answer()


@router.callback_query(F.data == "clock_accept_disclaimer")
async def clock_accept(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Disclaimer qabul qilindi — shrift tanlash."""
    await _show_font_selection(callback, session, db_user, page=1)


@router.callback_query(F.data == "clock_fonts")
@router.callback_query(F.data.startswith("clock_fonts_page:"))
async def clock_fonts_pagination(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Shrift tanlash sahifasi."""
    page = 1
    if ":" in callback.data:
        try:
            page = int(callback.data.split(":")[1])
        except ValueError:
            page = 1

    await _show_font_selection(callback, session, db_user, page=page)


@router.callback_query(F.data == "clock_noop")
async def clock_noop_handler(callback: CallbackQuery) -> None:
    """Paginatsiya sahifa raqami bosilganda."""
    await callback.answer()


async def _show_font_selection(
    callback: CallbackQuery,
    session: AsyncSession,
    db_user: User,
    page: int = 1,
) -> None:
    """Shrift tanlash menyusini ko'rsatadi (paginatsiya bilan)."""
    plan = await get_user_active_plan(session, db_user.id)
    is_ultimate = plan == "ultimate"
    total_count = "60" if is_ultimate else "25"

    text = (
        f"{E_ART} <b>Shrift tanlang ({total_count} xil dizayn)</b>\n\n"
        f"Har bir tugmada Toshkent vaqti (12:34) ko'rinishi berilgan.\n"
        f"O'zingizga yoqqanini tanlang 👇"
    )
    if not is_ultimate:
        text += f"\n\n{E_LOCK} <i>Pro tarifda 25 ta, Ultimate tarifda 60 xil lyuks shriftlar mavjud!</i>"

    await callback.message.edit_text(
        text, reply_markup=clock_fonts_kb(is_ultimate=is_ultimate, page=page)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("clock_font:"))
async def clock_set_font(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Shriftni tanlash va soatni yoqish."""
    font_value = callback.data.split(":")[1]

    try:
        font_style = ClockFontStyle(font_value)
    except ValueError:
        await callback.answer("❌ Noto'g'ri shrift", show_alert=True)
        return

    sessions = await get_active_sessions(session, db_user.id)
    if not sessions:
        await callback.answer("❌ Avval hisob ulang!", show_alert=True)
        return

    user_session = sessions[0]
    client = await get_client(user_session.id, user_session.session_string)
    if not client:
        await callback.answer("❌ Sessiya bilan bog'lanib bo'lmadi", show_alert=True)
        return

    # Asl familiyani olish (backup)
    _, original_last = await get_current_name(client)

    # ProfileClock yaratish yoki yangilash
    clock = db_user.profile_clock
    if clock is None:
        clock = ProfileClock(
            user_id=db_user.id,
            session_id=user_session.id,
            font_style=font_style,
            is_enabled=True,
            original_last_name=original_last,
            disclaimer_accepted=True,
        )
        session.add(clock)
    else:
        clock.font_style = font_style
        clock.is_enabled = True
        clock.session_id = user_session.id
        clock.disclaimer_accepted = True
        if not clock.original_last_name:
            clock.original_last_name = original_last

    await session.flush()

    preview = get_font_preview(font_style)
    await callback.message.edit_text(
        f"✅ <b>Profil soati yoqildi!</b>\n\n"
        f"🎨 Shrift: {preview}\n"
        f"🕐 Soat har daqiqada yangilanadi.\n\n"
        f"ℹ️ O'chirish uchun «Profil soati» menyusiga boring.",
        reply_markup=back_kb("profile_clock"),
    )
    await callback.answer()


@router.callback_query(F.data == "clock_disable")
async def clock_disable(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Soatni o'chirish va asl familiyani qaytarish."""
    clock = db_user.profile_clock
    if not clock:
        await callback.answer("Soat yoqilmagan", show_alert=True)
        return

    clock.is_enabled = False

    # Asl familiyani qaytarish
    if clock.session_id:
        user_session = await session.get(UserSession, clock.session_id)
        if user_session:
            client = await get_client(user_session.id, user_session.session_string)
            if client:
                await restore_last_name(client, clock.original_last_name or "")

    await session.flush()

    await callback.message.edit_text(
        "✅ <b>Profil soati o'chirildi!</b>\n\n"
        "Asl familiyangiz qaytarildi.",
        reply_markup=back_kb("profile_clock"),
    )
    await callback.answer()


@router.callback_query(F.data == "clock_fonts")
async def clock_change_font(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Shriftni o'zgartirish."""
    await _show_font_selection(callback, session, db_user)
