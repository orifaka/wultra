# ============================================================
#  app/states/tag_states.py — Metka sozlamalari FSM holatlari
# ============================================================
from aiogram.fsm.state import State, StatesGroup


class TagSettingsStates(StatesGroup):
    """Metka sozlamalari holatlari."""
    waiting_custom_words = State()
