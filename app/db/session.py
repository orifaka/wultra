# ============================================================
#  app/db/session.py — Async Engine va Session boshqaruvi
# ============================================================
"""
SQLite asinxron ulanish sozlamalari (aiosqlite).
NullPool va PRAGMA sozlamalari bilan:
  • NullPool: har bir operatsiya uchun yangi ulanish (lock oldini oladi)
  • connect_args timeout=60: lock bo'lsa kutish
  • WAL mode: concurrent read/write tezligini oshiradi
  • busy_timeout=60000: ichki kutish mexanizmi
"""
from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.config import settings

# ── Async Engine ──────────────────────────────────────────────
# SQLite uchun NullPool + timeout=60 — "database is locked" xatolarini butunlay bartaraf etadi
async_engine = create_async_engine(
    url=settings.database_url,
    echo=False,
    connect_args={
        "timeout": 60.0,
        "check_same_thread": False,
    },
    poolclass=NullPool,
)


@event.listens_for(async_engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Har bir ulanishda PRAGMA sozlamalarini qo'llash."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA synchronous=NORMAL;")
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA busy_timeout=60000;")
    except Exception:
        pass
    finally:
        cursor.close()


# ── Session Factory ───────────────────────────────────────────
async_session_factory = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Har bir so'rov uchun mustaqil session beradi."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
