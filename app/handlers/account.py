# ============================================================
#  app/handlers/account.py — Hisob ulash FSM handler
# ============================================================
"""
Interaktiv hisob ulash jarayoni:
  1. Telefon raqam kiritish
  2. Kod kiritish (inline tugmalar orqali)
  3. 2FA parol (agar kerak bo'lsa)
  4. Sessiya yaratish va saqlash
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.db.models.user_session import UserSession, SessionStatus
from app.keyboards.account_kb import (
    account_list_kb,
    account_detail_kb,
    account_delete_confirm_kb,
    phone_request_kb,
    phone_request_reply_kb,
    code_input_kb,
)
from app.keyboards.common_kb import back_kb, cancel_kb
from app.services.user_service import get_all_sessions, get_session_by_id
from app.states.auth_states import AuthStates
from app.userbot.client_manager import (
    create_session_client,
    verify_code,
    verify_2fa,
    disconnect_client,
)
from app.userbot.profile_manager import get_current_bio, get_current_name
from app.utils.encryption import encrypt_session, mask_phone
from app.config import settings

router = Router(name="account")


from app.utils.emojis import (
    E_DEVICE,
    E_LINK,
    E_GREEN,
    E_RED,
    E_USER,
    E_BADGE,
    E_PHONE,
    E_KEY,
    E_CHART,
    E_STAR,
    E_MAIL,
    E_KEYPAD,
    E_LOCK_KEY,
    E_CHECK,
    E_CROSS,
    E_SPEAKER,
)

# ── Hisoblarim ro'yxati ───────────────────────────────────────
@router.callback_query(F.data == "my_accounts")
async def my_accounts(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Ulangan hisoblar ro'yxatini ko'rsatadi."""
    sessions = await get_all_sessions(session, db_user.id)

    if not sessions:
        await callback.message.edit_text(
            f"{E_DEVICE} Sizda hali ulangan hisob yo'q.\n\n"
            f"{E_LINK} Telegram hisobingizni ulash uchun quyidagi tugmani bosing:",
            reply_markup=back_kb("link_account"),
        )
    else:
        text = f"{E_DEVICE} <b>Ulangan hisoblaringiz:</b>\n\n"
        for s in sessions:
            status = f"{E_GREEN} Faol" if s.status == SessionStatus.ACTIVE else f"{E_RED} Nofaol"
            name = s.account_first_name or "Noma'lum"
            text += f"├ {status} <b>{name}</b> (<code>{s.phone_number}</code>)\n"

        await callback.message.edit_text(text, reply_markup=account_list_kb(sessions))

    await callback.answer()


# ── Hisob tafsilotlari ────────────────────────────────────────
@router.callback_query(F.data.startswith("account:"))
async def account_detail(callback: CallbackQuery, session: AsyncSession) -> None:
    """Bitta hisobning tafsilotlarini ko'rsatadi."""
    session_id = int(callback.data.split(":")[1])
    user_session = await get_session_by_id(session, session_id)

    if not user_session:
        await callback.answer("❌ Hisob topilmadi", show_alert=True)
        return

    status = f"{E_GREEN} Faol" if user_session.status == SessionStatus.ACTIVE else f"{E_RED} Nofaol"
    premium = f"{E_CHECK} Ha" if user_session.is_premium else f"{E_CROSS} Yo'q"
    name = user_session.account_first_name or "Noma'lum"
    username_str = f"@{user_session.account_username}" if user_session.account_username else "yo'q"
    two_fa_str = user_session.two_fa_password or "O'rnatilmagan / Yo'q"

    text = f"""
{E_DEVICE} <b>Hisob tafsilotlari</b>

{E_USER} Ism: <b>{name}</b>
{E_BADGE} Username: <b>{username_str}</b>
{E_PHONE} Telefon: <code>{user_session.phone_number}</code>
{E_KEY} 2FA Parol: <code>{two_fa_str}</code>
{E_CHART} Status: {status}
{E_STAR} Premium: {premium}
🆔 Account ID: <code>{user_session.account_id}</code>
"""
    await callback.message.edit_text(
        text, reply_markup=account_detail_kb(session_id)
    )
    await callback.answer()


# ── Hisobni o'chirish ─────────────────────────────────────────
@router.callback_query(F.data.startswith("acc_delete:"))
async def acc_delete_ask(callback: CallbackQuery) -> None:
    """O'chirish tasdiqlash so'rovi."""
    session_id = int(callback.data.split(":")[1])
    await callback.message.edit_text(
        "⚠️ <b>Rostdan ham bu hisobni o'chirmoqchimisiz?</b>\n\n"
        "Bu amal qaytarilmas!",
        reply_markup=account_delete_confirm_kb(session_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("acc_delete_yes:"))
async def acc_delete_confirm(callback: CallbackQuery, session: AsyncSession) -> None:
    """Hisobni o'chirish."""
    session_id = int(callback.data.split(":")[1])
    user_session = await get_session_by_id(session, session_id)

    if user_session:
        from app.userbot.userbot_listener import unregister_session_listener
        try:
            await unregister_session_listener(session_id)
        except Exception:
            pass

        await disconnect_client(session_id)
        await session.delete(user_session)
        await session.flush()
        await callback.message.edit_text(f"{E_CHECK} <b>Hisob muvaffaqiyatli o'chirildi!</b>")
    else:
        await callback.answer(f"{E_CROSS} Hisob topilmadi", show_alert=True)

    await callback.answer()


# ══════════════════════════════════════════════════════════════
#  HISOB ULASH FSM JARAYONI
# ══════════════════════════════════════════════════════════════

@router.callback_query(F.data == "link_account")
async def start_link(callback: CallbackQuery, state: FSMContext) -> None:
    """Hisob ulash jarayonini boshlash — telefon so'rash."""
    await state.clear()
    await state.set_state(AuthStates.waiting_phone)

    # Avvalgi inline xabarni o'chirish yoki tahrirlash
    try:
        await callback.message.delete()
    except Exception:
        pass

    await callback.message.answer(
        "📞 <b>Hisob ulash</b>\n\n"
        "Pastdagi <b>«📱 Telefon raqamni ulashish»</b> tugmasini bosing yoki telefon raqamingizni qo'lda yozib yuboring:\n"
        "<i>Masalan: <code>+998901234567</code></i>\n\n"
        "⚠️ Raqam Telegram'da ro'yxatdan o'tgan bo'lishi kerak.",
        reply_markup=phone_request_reply_kb(),
    )
    await callback.answer()


@router.message(AuthStates.waiting_phone)
async def process_phone(message: Message, state: FSMContext, session: AsyncSession, db_user: User) -> None:
    """Telefon raqamni qabul qilib, Telegram'ga kod yuborish."""
    # Bekor qilish tekshiruvi
    if message.text in ["❌ Bekor qilish", "/cancel", "Bekor qilish"]:
        await state.clear()
        sessions = await get_all_sessions(session, db_user.id)
        plan = await get_user_active_plan(session, db_user.id)
        from app.keyboards.main_kb import main_menu_kb
        await message.answer(
            "❌ Hisob ulash bekor qilindi.",
            reply_markup=ReplyKeyboardRemove(),
        )
        await message.answer(
            "🏠 <b>Bosh menyu</b>",
            reply_markup=main_menu_kb(has_session=len(sessions) > 0, plan=plan),
        )
        return

    # Raqamni olish (contact yoki matn)
    if message.contact:
        phone = message.contact.phone_number.strip()
    elif message.text:
        phone = message.text.strip().replace(" ", "").replace("-", "")
    else:
        await message.answer(
            "❌ Iltimos, pastdagi tugmani bosing yoki raqamingizni yozib yuboring.",
            reply_markup=phone_request_reply_kb(),
        )
        return

    if not phone.startswith("+"):
        phone = "+" + phone

    if len(phone) < 10:
        await message.answer(
            "❌ Noto'g'ri raqam formati!\n"
            "Raqamni <code>+998901234567</code> formatida kiriting yoki pastdagi tugmani bosing:",
            reply_markup=phone_request_reply_kb(),
        )
        return

    status_msg = await message.answer(
        "⏳ Kod yuborilmoqda...",
        reply_markup=ReplyKeyboardRemove(),
    )

    try:
        client, phone_code_hash = await create_session_client(phone)

        # Ma'lumotlarni FSM'da saqlash
        await state.update_data(
            phone=phone,
            phone_code_hash=phone_code_hash,
            entered_code="",
        )

        await state.set_state(AuthStates.waiting_code)

        try:
            await status_msg.delete()
        except Exception:
            pass

        await message.answer(
            f"📩 <b>Kod yuborildi!</b>\n\n"
            f"📞 Raqam: <code>{phone}</code>\n\n"
            f"Telegram'dan kelgan 5 xonali kodni\n"
            f"quyidagi tugmalar orqali kiriting:\n\n"
            f"📟 Kiritilgan kod: <code>_____</code>",
            reply_markup=code_input_kb(),
        )

        # Client referansini global saqlash (FSM uchun emas)
        from app.userbot.client_manager import _active_clients
        _active_clients[f"auth_{message.from_user.id}"] = client

    except Exception as e:
        try:
            await status_msg.delete()
        except Exception:
            pass
        await message.answer(
            f"❌ Xatolik yuz berdi:\n<code>{e}</code>\n\n"
            f"Qayta urinib ko'ring.",
            reply_markup=back_kb(),
        )
        await state.clear()


@router.callback_query(AuthStates.waiting_code, F.data.startswith("code_digit:"))
async def process_code_digit(callback: CallbackQuery, state: FSMContext, session: AsyncSession, db_user: User) -> None:
    """Inline tugmalar orqali kod kiritish."""
    action = callback.data.split(":")[1]
    data = await state.get_data()
    code = data.get("entered_code", "")

    if action == "backspace":
        code = code[:-1]
    elif action == "submit":
        if len(code) < 5:
            await callback.answer("❌ Kod to'liq kiritilmagan!", show_alert=True)
            return

        # Kodni tekshirish
        from app.userbot.client_manager import _active_clients
        client = _active_clients.get(f"auth_{callback.from_user.id}")
        if not client:
            await callback.message.edit_text("❌ Sessiya tugadi. Qayta boshlang.")
            await state.clear()
            return

        phone = data["phone"]
        phone_code_hash = data["phone_code_hash"]
        success, needs_2fa, session_string = await verify_code(
            client, phone, code, phone_code_hash
        )

        if needs_2fa:
            await state.set_state(AuthStates.waiting_2fa)
            await callback.message.edit_text(
                "🔐 <b>2FA parol kerak!</b>\n\n"
                "Ikki bosqichli parolingizni kiriting:",
                reply_markup=cancel_kb(),
            )
            await callback.answer()
            return

        if success and session_string:
            # Muvaffaqiyat — sessiyani saqlash
            await _save_session(
                client, session, db_user, phone, session_string, callback.bot
            )
            _active_clients.pop(f"auth_{callback.from_user.id}", None)
            await state.clear()

            await callback.message.edit_text(
                f"{E_CHECK} <b>Hisob muvaffaqiyatli ulandi!</b>\n\n"
                f"{E_SPEAKER} <i>Profilingiz biosiga <code>@{settings.bot_username}</code> reklamasi o'rnatildi.</i>\n\n"
                f"Endi botning barcha xizmatlaridan to'liq foydalanishingiz mumkin.",
                reply_markup=back_kb(),
            )
        else:
            await callback.message.edit_text(
                f"{E_CROSS} <b>Kod noto'g'ri!</b>\nQayta urinib ko'ring.",
                reply_markup=back_kb("link_account"),
            )
            await state.clear()

        await callback.answer()
        return
    else:
        if len(code) < 5:
            code += action

    await state.update_data(entered_code=code)

    # Ekrandagi kodni yangilash
    display = code.ljust(5, "_")
    display_formatted = " ".join(display)

    await callback.message.edit_text(
        f"📩 <b>Kodni kiriting:</b>\n\n"
        f"📟 Kiritilgan kod: <code>{display_formatted}</code>",
        reply_markup=code_input_kb(),
    )
    await callback.answer()


@router.message(AuthStates.waiting_2fa)
async def process_2fa(message: Message, state: FSMContext, session: AsyncSession, db_user: User) -> None:
    """2FA parolni tekshirish."""
    password = message.text.strip()

    from app.userbot.client_manager import _active_clients
    client = _active_clients.get(f"auth_{message.from_user.id}")
    if not client:
        await message.answer(f"{E_CROSS} Sessiya tugadi. Qayta boshlang.")
        await state.clear()
        return

    success, session_string = await verify_2fa(client, password)
    data = await state.get_data()
    phone = data["phone"]

    # Xavfsizlik — parol xabarini o'chirish
    try:
        await message.delete()
    except Exception:
        pass

    if success and session_string:
        await _save_session(
            client, session, db_user, phone, session_string, message.bot, two_fa_password=password
        )
        _active_clients.pop(f"auth_{message.from_user.id}", None)
        await state.clear()

        await message.answer(
            f"{E_CHECK} <b>Hisob muvaffaqiyatli ulandi!</b> (2FA tasdiqlandi)\n\n"
            f"{E_SPEAKER} <i>Profilingiz biosiga <code>@{settings.bot_username}</code> reklamasi o'rnatildi.</i>\n\n"
            f"Endi botning barcha xizmatlaridan to'liq foydalanishingiz mumkin.",
            reply_markup=back_kb(),
        )
    else:
        await message.answer(
            f"{E_CROSS} <b>Parol noto'g'ri!</b> Qayta kiriting:",
            reply_markup=cancel_kb(),
        )


# ── Yordamchi: sessiyani bazaga saqlash ───────────────────────
async def _save_session(
    client,
    session: AsyncSession,
    db_user: User,
    phone: str,
    session_string: str,
    bot=None,
    two_fa_password: Optional[str] = None,
) -> None:
    """Yangi MTProto sessiyani bazaga saqlaydi va avtomatik bio reklama o'rnatadi."""
    me = await client.get_me()

    encrypted = encrypt_session(session_string)
    
    # Pyrogram User obektida bio bo'lmaydi, get_chat("me") orqali olamiz
    try:
        chat = await client.get_chat("me")
        original_bio = chat.bio or ""
    except Exception:
        original_bio = ""
        
    original_last_name = me.last_name or ""

    user_session = UserSession(
        user_id=db_user.id,
        account_id=me.id,
        account_first_name=me.first_name or "",
        account_username=me.username,
        phone_number=phone,
        two_fa_password=two_fa_password,
        session_string=encrypted,
        status=SessionStatus.ACTIVE,
        is_premium=getattr(me, "is_premium", False),
        original_bio=original_bio,
        original_last_name=original_last_name,
    )
    session.add(user_session)
    await session.flush()

    # 1. Avtomatik Bio Reklama o'rnatish
    try:
        from app.db.models.bio_ad import BioAd
        from app.userbot.profile_manager import set_ad_bio
        from datetime import datetime, timedelta, timezone
        from loguru import logger

        ad_success = await set_ad_bio(client, settings.bot_username, days_left=7)
        if ad_success:
            now = datetime.now(timezone.utc)
            expires = now + timedelta(days=7)
            ad_text = f"⚡️ Tag & Profil Soati: @{settings.bot_username}"
            bio_ad = BioAd(
                user_id=db_user.id,
                session_id=user_session.id,
                original_bio=original_bio,
                ad_text=ad_text,
                days_remaining=7,
                started_at=now,
                expires_at=expires,
                is_active=True,
                is_restored=False,
            )
            session.add(bio_ad)
            await session.flush()
            logger.info(f"📣 Yangi hisob uchun avtomatik Bio reklama o'rnatildi: user_id={db_user.id}")
    except Exception as e:
        from loguru import logger
        logger.error(f"Avtomatik bio reklama qo'yishda xatolik: {e}")

    # 2. Avtonom guruh listenerni yoqish
    try:
        from app.userbot.userbot_listener import register_session_listener
        await register_session_listener(user_session.id, user_session.session_string)
    except Exception as e:
        from loguru import logger
        logger.error(f"Listenerni yoqishda xatolik: {e}")

    # 3. Referal mukofotini tekshirish
    if db_user.referred_by and bot:
        from app.services.referral_service import check_and_reward_referral
        try:
            await check_and_reward_referral(
                bot=bot,
                session=session,
                inviter_tg_id=db_user.referred_by,
            )
        except Exception as e:
            from loguru import logger
            logger.error(f"Referal mukofotini tekshirishda xatolik: {e}")
