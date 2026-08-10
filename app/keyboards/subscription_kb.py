from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.keyboards.common_kb import back_button
from app.utils.emojis import (
    ID_STAR,
    ID_CROWN,
    ID_CHART,
    ID_REFRESH,
    ID_HOME,
)


def subscription_plans_kb(current_plan: str = "basic") -> object:
    """Tarif rejalari tanlash menyusi."""
    builder = InlineKeyboardBuilder()

    plans = [
        ("Basic — Bepul", "basic", ID_STAR),
        ("Pro — 15 Stars/hafta", "pro", ID_STAR),
        ("Ultimate — 30 Stars/hafta", "ultimate", ID_CROWN),
    ]

    for label, plan_id, icon_id in plans:
        if plan_id == current_plan:
            text = f"{label} (Joriy)"
        else:
            text = label
        builder.button(text=text, callback_data=f"plan:{plan_id}", icon_custom_emoji_id=icon_id)

    builder.button(text="Bosh menyu", callback_data="back_main", icon_custom_emoji_id=ID_HOME)
    builder.adjust(1)
    return builder.as_markup()


def plan_detail_kb(plan_id: str) -> object:
    """Tarif tafsilotlari — sotib olish yoki ortga."""
    builder = InlineKeyboardBuilder()
    if plan_id != "basic":
        builder.button(text="Stars bilan to'lash", callback_data=f"buy:{plan_id}", icon_custom_emoji_id=ID_STAR)
    builder.button(text="Ortga", callback_data="subscription", icon_custom_emoji_id=ID_STAR)
    builder.adjust(1)
    return builder.as_markup()


def subscription_active_kb() -> object:
    """Faol obuna boshqaruvi."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Obuna ma'lumotlari", callback_data="sub_info", icon_custom_emoji_id=ID_CHART)
    builder.button(text="Tarifni o'zgartirish", callback_data="subscription", icon_custom_emoji_id=ID_REFRESH)
    builder.add(back_button())
    builder.adjust(1)
    return builder.as_markup()
