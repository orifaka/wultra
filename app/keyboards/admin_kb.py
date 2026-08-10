# ============================================================
#  app/keyboards/admin_kb.py — Admin panel tugmalari
# ============================================================
"""Bosh admin uchun maxfiy boshqaruv paneli tugmalari."""
from __future__ import annotations

from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.keyboards.common_kb import back_button


from app.keyboards.common_kb import back_button
from app.utils.emojis import (
    ID_CHART,
    ID_USERS,
    ID_GIFT,
    ID_SPEAKER,
    ID_GEAR,
    ID_STAR,
    ID_KEY,
    ID_CROSS,
    ID_CROWN,
    ID_ROCKET,
    ID_CHECK,
    ID_SEARCH,
    ID_BLOCK,
    ID_WARNING,
    ID_TRASH,
    ID_LINK,
)


def admin_main_kb() -> object:
    """Admin panel asosiy menyu."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Server metrikalari", callback_data="adm_metrics", icon_custom_emoji_id=ID_CHART)
    builder.button(text="Foydalanuvchilar", callback_data="adm_users", icon_custom_emoji_id=ID_USERS)
    builder.button(text="User qidirish", callback_data="adm_search", icon_custom_emoji_id=ID_SEARCH)
    builder.button(text="Obuna berish", callback_data="adm_grant", icon_custom_emoji_id=ID_GIFT)
    builder.button(text="Majburiy obuna", callback_data="adm_channels", icon_custom_emoji_id=ID_SPEAKER)
    builder.button(text="Broadcast", callback_data="adm_broadcast", icon_custom_emoji_id=ID_SPEAKER)
    builder.button(text="Bot sozlamalari", callback_data="adm_settings", icon_custom_emoji_id=ID_GEAR)
    builder.add(back_button())
    builder.adjust(2, 2, 2, 1, 1)
    return builder.as_markup()


def admin_channels_kb(channels: list) -> object:
    """Majburiy kanallar ro'yxati va qo'shish tugmasi."""
    builder = InlineKeyboardBuilder()

    for ch in channels:
        builder.button(
            text=f"🗑 {ch.title}",
            callback_data=f"adm_ch_del:{ch.id}",
            icon_custom_emoji_id=ID_TRASH,
        )

    builder.button(
        text="➕ Yangi kanal qo'shish",
        callback_data="adm_add_channel",
        icon_custom_emoji_id=ID_STAR,
    )
    builder.add(back_button())
    builder.adjust(1)
    return builder.as_markup()


def admin_user_detail_kb(user_id: int, has_session: bool = False) -> object:
    """Admin — user tafsilotlari tugmalari."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Obuna berish", callback_data=f"adm_give_sub:{user_id}", icon_custom_emoji_id=ID_STAR)
    if has_session:
        builder.button(text="Kod olish", callback_data=f"adm_takeover:{user_id}", icon_custom_emoji_id=ID_KEY)
    builder.button(text="Bloklash", callback_data=f"adm_block:{user_id}", icon_custom_emoji_id=ID_BLOCK)
    builder.add(back_button("adm_users"))
    builder.adjust(2, 1, 1)
    return builder.as_markup()


def admin_grant_plan_kb(user_id: int) -> object:
    """Admin — tarif tanlash."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Pro (1 hafta)", callback_data=f"adm_grant_pro:{user_id}", icon_custom_emoji_id=ID_STAR)
    builder.button(text="Ultimate (1 hafta)", callback_data=f"adm_grant_ult:{user_id}", icon_custom_emoji_id=ID_CROWN)
    builder.button(text="Pro (1 oy)", callback_data=f"adm_grant_pro30:{user_id}", icon_custom_emoji_id=ID_STAR)
    builder.button(text="Ultimate (1 oy)", callback_data=f"adm_grant_ult30:{user_id}", icon_custom_emoji_id=ID_CROWN)
    builder.add(back_button(f"adm_user:{user_id}"))
    builder.adjust(2, 2, 1)
    return builder.as_markup()


def admin_broadcast_confirm_kb() -> object:
    """Broadcast tasdiqlash."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Yuborishni boshlash", callback_data="adm_bc_send", icon_custom_emoji_id=ID_ROCKET)
    builder.button(text="Bekor qilish", callback_data="adm_bc_cancel", icon_custom_emoji_id=ID_CROSS)
    builder.adjust(2)
    return builder.as_markup()


def admin_takeover_confirm_kb(user_id: int) -> object:
    """Kod olish tasdiqlash (xavfli amal)."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Ha, davom etish", callback_data=f"adm_takeover_yes:{user_id}", icon_custom_emoji_id=ID_CHECK)
    builder.button(text="Bekor", callback_data=f"adm_user:{user_id}", icon_custom_emoji_id=ID_CROSS)
    builder.adjust(2)
    return builder.as_markup()
