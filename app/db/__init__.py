# ============================================================
#  app/db/__init__.py — Ma'lumotlar bazasi paketi
# ============================================================
"""DB paketi — engine, session va barcha modellarni eksport qiladi."""

from app.db.session import async_engine, async_session_factory, get_session
from app.db.base import Base

__all__ = [
    "async_engine",
    "async_session_factory",
    "get_session",
    "Base",
]
