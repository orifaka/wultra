# ============================================================
#  app/handlers/tag_settings.py — Metka sozlamalari handler
# ============================================================
"""
Foydalanuvchi metka uslubi, soni va so'zlar bazasini boshqarishi uchun handler.
"""
from __future__ import annotations

import html
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.keyboards.common_kb import cancel_kb
from app.keyboards.tag_settings_kb import (
    tag_settings_main_kb,
    tag_batch_kb,
    tag_words_kb,
)
from app.services.tag_words_service import (
    get_user_tag_words,
    serialize_words,
    parse_words_input,
    DEFAULT_TAG_WORDS,
)
from app.states.tag_states import TagSettingsStates

from app.utils.emojis import (
    E_TAG,
    E_GEAR,
    E_NUMBERS,
    E_ART,
    E_MEMO,
    E_DICE,
    E_BULLET,
    E_CHAT,
    E_PEN,
    E_REFRESH,
    E_TRASH,
    E_CHECK,
    E_CROSS,
)

router = Router(name="tag_settings")


# ── Metka sozlamalari bosh menyusi ────────────────────────────
@router.callback_query(F.data == "tag_settings")
async def show_tag_settings(callback: CallbackQuery, db_user: User) -> None:
    """Metka sozlamalari panelini ko'rsatadi."""
    words = get_user_tag_words(db_user.tag_words)
    batch_size = db_user.tag_batch_size or 5
    tag_mode = db_user.tag_mode or "standard"

    mode_text = f"{E_DICE} Turli so'zlar bilan" if tag_mode == "words" else f"{E_BULLET} Oddiy (Standart)"

    text = f"""
{E_TAG} <b>Metka Sozlamalari</b>

Guruhlarda metka qilish uslubi va a'zolar sonini o'zingizga moslab sozlashingiz mumkin.

{E_GEAR} <b>Joriy sozlamalaringiz:</b>
├ {E_NUMBERS} Metka soni: <b>{batch_size} talik</b>
├ {E_ART} Metka uslubi: <b>{mode_text}</b>
└ {E_MEMO} So'zlar bazasi: <b>{len(words)} ta so'z</b>

👇 O'zgartirish uchun kerakli bo'limni tanlang:
"""
    await callback.message.edit_text(
        text,
        reply_markup=tag_settings_main_kb(batch_size, tag_mode, len(words)),
    )
    await callback.answer()


# ── Metka sonini o'zgartirish ──────────────────────────────────
@router.callback_query(F.data == "tag_set_batch")
async def show_batch_selection(callback: CallbackQuery, db_user: User) -> None:
    """Metka sonini tanlash oynasi."""
    batch_size = db_user.tag_batch_size or 5
    text = f"""
{E_NUMBERS} <b>Metka sonini tanlang:</b>

Har bir xabarda nechta guruh a'zosi tag qilinishini belgilang.
<i>Masalan: 1 talik tanlansa, har bir a'zo alohida xabarda tag qilinadi.</i>
"""
    await callback.message.edit_text(
        text,
        reply_markup=tag_batch_kb(batch_size),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("tag_batch:"))
async def save_batch_selection(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Tanlangan metka sonini saqlash."""
    new_batch = int(callback.data.split(":")[1])
    db_user.tag_batch_size = new_batch
    await session.flush()

    await callback.answer(f"{E_CHECK} {new_batch} talik metka tanlandi!", show_alert=False)
    await show_tag_settings(callback, db_user)


# ── Metka uslubini o'zgartirish (Toggle) ───────────────────────
@router.callback_query(F.data == "tag_toggle_mode")
async def toggle_tag_mode(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Uslubni oddiy va turli so'zlar o'rtasida almashtirish."""
    current = db_user.tag_mode or "standard"
    new_mode = "words" if current == "standard" else "standard"
    db_user.tag_mode = new_mode
    await session.flush()

    label = "Turli so'zlar bilan" if new_mode == "words" else "Oddiy"
    await callback.answer(f"{E_CHECK} Uslub o'zgardi: {label}", show_alert=False)
    await show_tag_settings(callback, db_user)


# ── So'zlar ro'yxatini ko'rish ────────────────────────────────
@router.callback_query(F.data == "tag_words_list")
async def show_words_list(callback: CallbackQuery, db_user: User) -> None:
    """Foydalanuvchi so'zlar ro'yxatini ko'rsatish."""
    words = get_user_tag_words(db_user.tag_words)

    if not words:
        words_preview = "<i>Hozircha birorta ham so'z yo'q.</i>"
    else:
        sample = words[:15]
        items = "\n".join([f"├ {E_CHAT} {html.escape(w)}" for w in sample])
        if len(words) > 15:
            items += f"\n└ <i>... va yana {len(words) - 15} ta so'z</i>"
        words_preview = items

    text = f"""
{E_MEMO} <b>Metka So'zlar Bazasi</b>

{E_DICE} <b>Turli so'zlar bilan metka</b> rejimida har bir a'zoga ushbu ro'yxatdagi so'zlar navbat bilan biriktiriladi.

📋 <b>Mavjud so'zlar ({len(words)} ta):</b>
{words_preview}

👇 Yangi so'zlar qo'shishingiz yoki tiklashingiz mumkin:
"""
    await callback.message.edit_text(
        text,
        reply_markup=tag_words_kb(),
    )
    await callback.answer()


# ── So'zlarni tiklash ─────────────────────────────────────────
@router.callback_query(F.data == "tag_reset_words")
async def reset_tag_words(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Standart so'zlarni tiklash."""
    db_user.tag_words = serialize_words(DEFAULT_TAG_WORDS)
    await session.flush()

    await callback.answer(f"{E_REFRESH} Standart so'zlar tiklandi!", show_alert=True)
    await show_words_list(callback, db_user)


# ── Barcha so'zlarni tozalash ─────────────────────────────────
@router.callback_query(F.data == "tag_clear_words")
async def clear_tag_words(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Barcha so'zlarni tozalash."""
    db_user.tag_words = "[]"
    await session.flush()

    await callback.answer(f"{E_TRASH} So'zlar tozalandi!", show_alert=True)
    await show_words_list(callback, db_user)


# ── Yangi so'zlar qo'shish (FSM) ──────────────────────────────
@router.callback_query(F.data == "tag_add_words")
async def start_add_words(callback: CallbackQuery, state: FSMContext) -> None:
    """So'z qo'shish FSM holatiga o'tish."""
    from app.states.tag_states import TagSettingsStates

    await state.set_state(TagSettingsStates.waiting_custom_words)
    text = f"""
{E_PEN} <b>Yangi so'zlarni yuboring:</b>

So'zlarni har birini yangi qatorda yoki vergul bilan ajratib yuboring:

<i>Masalan:</i>
<code>Salom
Qalesiz
Yaxshimisiz
Keling
Gruppaga kiring</code>
"""
    await callback.message.edit_text(text, reply_markup=cancel_kb())
    await callback.answer()


@router.message(TagSettingsStates.waiting_custom_words, F.text)
async def process_add_words(message: Message, state: FSMContext, session: AsyncSession, db_user: User) -> None:
    """Kiritilgan yangi so'zlarni saqlash."""
    from app.keyboards.common_kb import back_kb

    new_words = parse_words_input(message.text)
    if not new_words:
        await message.answer(
            f"{E_CROSS} Hech qanday so'z topilmadi. Qayta kiriting yoki bekor qiling:",
            reply_markup=cancel_kb(),
        )
        return

    current_words = get_user_tag_words(db_user.tag_words)
    # Qo'shish
    combined = current_words + new_words
    db_user.tag_words = serialize_words(combined)
    await session.flush()
    await state.clear()

    await message.answer(
        f"{E_CHECK} <b>{len(new_words)} ta yangi so'z qo'shildi!</b>\n\n"
        f"Jami so'zlar soni: <b>{len(get_user_tag_words(db_user.tag_words))} ta</b>",
        reply_markup=back_kb("tag_settings"),
    )
