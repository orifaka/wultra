# ============================================================
#  app/keyboards/main_kb.py — Asosiy menyu tugmalari
# ============================================================
from aiogram.utils.keyboard import InlineKeyboardBuilder
from app.utils.emojis import (
    ID_DEVICE,
    ID_LINK,
    ID_STAR,
    ID_CROWN,
    ID_GIFT,
    ID_TAG,
    ID_CLOCK,
    ID_SPEAKER,
    ID_INFO,
    ID_GEAR,
)


def main_menu_kb(has_session: bool = False, plan: str = "basic") -> object:
    """
    Bosh menyu inline keyboard.
    
    Args:
        has_session: Foydalanuvchi hisob ulaganmi
        plan: Joriy tarif (basic/pro/ultimate)
    """
    builder = InlineKeyboardBuilder()

    # ── 1-qator: Hisob ────────────────────────────────────────
    if has_session:
        builder.button(text="Hisoblarim", callback_data="my_accounts", icon_custom_emoji_id=ID_DEVICE)
    else:
        builder.button(text="Hisob ulash", callback_data="link_account", icon_custom_emoji_id=ID_LINK)

    # ── 2-qator: Obuna & Referal ──────────────────────────────
    if plan == "basic":
        builder.button(text="Premium olish", callback_data="subscription", icon_custom_emoji_id=ID_STAR)
    else:
        emoji_id = ID_STAR if plan == "pro" else ID_CROWN
        builder.button(text=f"Obunam ({plan.title()})", callback_data="subscription", icon_custom_emoji_id=emoji_id)

    builder.button(text="Bepul Premium (Referal)", callback_data="referral_menu", icon_custom_emoji_id=ID_GIFT)

    # ── 3-qator: Funksiyalar (Hisob ulangan bo'lsa) ───────────
    if has_session:
        builder.button(text="Profil soati", callback_data="profile_clock", icon_custom_emoji_id=ID_CLOCK)
        builder.button(text="Bio reklama", callback_data="bio_ad_menu", icon_custom_emoji_id=ID_SPEAKER)

    # ── 4-qator: Sozlamalar va Yordam ─────────────────────────
    builder.button(text="Sozlamalar", callback_data="settings", icon_custom_emoji_id=ID_GEAR)
    builder.button(text="Yordam", callback_data="help", icon_custom_emoji_id=ID_INFO)

    # ── Joylashish ───────────────────────────────────────────
    if has_session:
        builder.adjust(1, 2, 2, 2)
    else:
        builder.adjust(1, 2, 2)

    return builder.as_markup()
