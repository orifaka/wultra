# ============================================================
#  app/handlers/subscription.py — Obuna va Stars to'lov handler
# ============================================================
"""
Obuna tariflari, Telegram Stars orqali to'lov,
pre_checkout va successful_payment handler'lari.
"""
from __future__ import annotations

from aiogram import Router, F
from aiogram.types import (
    CallbackQuery,
    LabeledPrice,
    PreCheckoutQuery,
    Message,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User
from app.db.models.subscription import SubscriptionPlan
from app.keyboards.subscription_kb import (
    subscription_plans_kb,
    plan_detail_kb,
)
from app.keyboards.common_kb import back_kb
from app.services.user_service import get_user_active_plan
from app.services.subscription_service import (
    create_subscription,
    get_active_subscription,
)
from app.utils.helpers import format_remaining_time

from app.utils.emojis import (
    E_STAR,
    E_CROWN,
    E_CHECK,
    E_CROSS,
    E_CHART,
    E_CLOCK,
    E_PARTY,
    E_CALENDAR,
    E_CARD,
)

router = Router(name="subscription")


# ── Tarif tafsilotlari ────────────────────────────────────────
PLAN_DETAILS = {
    "basic": {
        "emoji": E_STAR,
        "name": "Basic",
        "price": 0,
        "features": [
            f"{E_CHECK} Hisob ulash (1 ta)",
            f"{E_CHECK} Tag qilish (100 ta/kun)",
            f"{E_CROSS} Profil soati",
            f"{E_CROSS} Bio reklama",
            f"{E_CROSS} Unicode shriftlar",
        ],
    },
    "pro": {
        "emoji": E_STAR,
        "name": "Pro",
        "price": 15,
        "features": [
            f"{E_CHECK} Hisob ulash (3 ta)",
            f"{E_CHECK} Tag qilish (cheksiz)",
            f"{E_CHECK} Profil soati (5 shrift)",
            f"{E_CHECK} Bio reklama",
            f"{E_CROSS} Maxsus shriftlar",
        ],
    },
    "ultimate": {
        "emoji": E_CROWN,
        "name": "Ultimate",
        "price": 30,
        "features": [
            f"{E_CHECK} Hisob ulash (10 ta)",
            f"{E_CHECK} Tag qilish (cheksiz + tez)",
            f"{E_CHECK} Profil soati (15 shrift)",
            f"{E_CHECK} Bio reklama",
            f"{E_CHECK} Barcha maxsus shriftlar",
        ],
    },
}


@router.callback_query(F.data == "subscription")
async def show_plans(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Barcha tarif rejalarini ko'rsatadi."""
    current = await get_user_active_plan(session, db_user.id)
    sub = await get_active_subscription(session, db_user.id)

    text = f"{E_STAR} <b>Obuna tariflari</b>\n\n"

    if sub and sub.plan != SubscriptionPlan.BASIC:
        remaining = format_remaining_time(sub.expires_at) if sub.expires_at else "Cheksiz"
        text += f"{E_CHART} Joriy tarifingiz: <b>{current.title()}</b>\n"
        text += f"{E_CLOCK} Qolgan vaqt: {remaining}\n\n"

    text += "Tarifni tanlang 👇"

    await callback.message.edit_text(
        text, reply_markup=subscription_plans_kb(current)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("plan:"))
async def plan_detail(callback: CallbackQuery, session: AsyncSession, db_user: User) -> None:
    """Tanlangan tarif tafsilotlarini ko'rsatadi."""
    plan_id = callback.data.split(":")[1]
    plan = PLAN_DETAILS.get(plan_id)

    if not plan:
        await callback.answer("❌ Tarif topilmadi", show_alert=True)
        return

    current = await get_user_active_plan(session, db_user.id)

    features = "\n".join(plan["features"])
    text = (
        f"{plan['emoji']} <b>{plan['name']} tarifi</b>\n\n"
        f"💰 Narx: <b>{plan['price']} Stars / hafta</b>\n\n"
        f"📋 Imkoniyatlar:\n{features}\n"
    )

    if plan_id == current:
        text += f"\n{E_CHECK} <i>Bu sizning joriy tarifingiz</i>"

    await callback.message.edit_text(
        text, reply_markup=plan_detail_kb(plan_id)
    )
    await callback.answer()


# ══════════════════════════════════════════════════════════════
#  TELEGRAM STARS TO'LOV
# ══════════════════════════════════════════════════════════════

@router.callback_query(F.data.startswith("buy:"))
async def buy_plan(callback: CallbackQuery) -> None:
    """Telegram Stars invoice yuboradi."""
    plan_id = callback.data.split(":")[1]
    plan = PLAN_DETAILS.get(plan_id)

    if not plan or plan["price"] == 0:
        await callback.answer("❌ Bu tarifni sotib olib bo'lmaydi", show_alert=True)
        return

    raw_emoji = "⭐" if plan_id == "pro" else "👑"
    await callback.message.answer_invoice(
        title=f"{raw_emoji} {plan['name']} obunasi",
        description=f"{plan['name']} tarifi — 1 haftalik obuna",
        payload=f"sub_{plan_id}_7d",
        currency="XTR",  # Telegram Stars
        prices=[LabeledPrice(label=f"{plan['name']} (1 hafta)", amount=plan["price"])],
    )
    await callback.answer()


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery) -> None:
    """To'lovni tasdiqlash (Telegram serveriga javob)."""
    await query.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment(message: Message, session: AsyncSession, db_user: User) -> None:
    """To'lov muvaffaqiyatli — obuna yaratish."""
    payment = message.successful_payment
    payload = payment.invoice_payload  # "sub_pro_7d" yoki "sub_ultimate_7d"
    charge_id = payment.telegram_payment_charge_id

    # Payload'dan tarif aniqlash
    parts = payload.split("_")
    plan_name = parts[1] if len(parts) > 1 else "pro"
    plan = SubscriptionPlan.PRO if plan_name == "pro" else SubscriptionPlan.ULTIMATE

    sub = await create_subscription(
        session=session,
        user_id=db_user.id,
        plan=plan,
        days=7,
        stars_paid=payment.total_amount,
        telegram_charge_id=charge_id,
        invoice_payload=payload,
    )

    plan_info = PLAN_DETAILS.get(plan_name, PLAN_DETAILS["pro"])
    await message.answer(
        f"{E_PARTY} <b>To'lov muvaffaqiyatli!</b>\n\n"
        f"{plan_info['emoji']} Tarif: <b>{plan_info['name']}</b>\n"
        f"💫 To'landi: {payment.total_amount} Stars\n"
        f"{E_CALENDAR} Muddat: 7 kun\n\n"
        f"Barcha premium funksiyalardan foydalaning! {E_STAR}",
        reply_markup=back_kb(),
    )
