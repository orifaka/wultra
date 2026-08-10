# ============================================================
#  app/states/auth_states.py — Hisob ulash FSM holatlari
# ============================================================
"""
Foydalanuvchi Telegram hisobini bot'ga ulash uchun
interaktiv FSM qadamlari:

  1. waiting_phone    — Telefon raqam kutilmoqda
  2. waiting_code     — Telegram tasdiqlash kodi
  3. waiting_2fa      — Ikki bosqichli parol (agar bor bo'lsa)
"""
from aiogram.fsm.state import State, StatesGroup


class AuthStates(StatesGroup):
    """Hisob ulash jarayonining FSM holatlari."""
    waiting_phone = State()       # Telefon raqam kiritish
    waiting_code = State()        # Telegram kodni kiritish
    waiting_2fa = State()         # 2FA parol kiritish


class BroadcastStates(StatesGroup):
    """Broadcast yaratish jarayoni."""
    waiting_text = State()        # Xabar matnini kiritish
    waiting_photo = State()       # Rasm yuborish (ixtiyoriy)
    waiting_buttons = State()     # Inline tugmalar (ixtiyoriy)
    confirm = State()             # Tasdiqlash


class AdminSearchStates(StatesGroup):
    """Admin panel — user qidirish."""
    waiting_username = State()    # Username kiritish


class AdminGrantStates(StatesGroup):
    """Admin panel — qo'lda obuna berish."""
    waiting_plan = State()        # Tarif tanlash
    waiting_duration = State()    # Muddat (kunlar)


class SettingsStates(StatesGroup):
    """Bot sozlamalarini tahrirlash."""
    waiting_value = State()       # Yangi qiymat kiritish


class AdminChannelStates(StatesGroup):
    """Admin panel — majburiy kanal qo'shish."""
    waiting_channel_id = State()    # @kanal yoki -100...
    waiting_title = State()         # Kanal nomi
    waiting_invite_link = State()   # https://t.me/...

