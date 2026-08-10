# ============================================================
#  app/db/models/__init__.py — Barcha modellarni eksport
# ============================================================
"""
Barcha ORM modellarni shu yerdan import qilish mumkin::

    from app.db.models import User, UserSession, Subscription, ...

Alembic uchun ham barcha modellar Base.metadata'ga ro'yxatdan o'tadi.
"""

from app.db.models.user import User
from app.db.models.user_session import UserSession
from app.db.models.subscription import Subscription, SubscriptionPlan
from app.db.models.broadcast import Broadcast, BroadcastStatus
from app.db.models.settings import BotSettings
from app.db.models.tag_job import TagJob, TagJobStatus
from app.db.models.tagged_message import TaggedMessage
from app.db.models.bio_ad import BioAd
from app.db.models.profile_clock import ProfileClock, ClockFontStyle
from app.db.models.required_channel import RequiredChannel

__all__ = [
    # Foydalanuvchi
    "User",
    "UserSession",
    # Obuna
    "Subscription",
    "SubscriptionPlan",
    # Broadcast
    "Broadcast",
    "BroadcastStatus",
    # Sozlamalar
    "BotSettings",
    # Metka (Taglash)
    "TagJob",
    "TagJobStatus",
    "TaggedMessage",
    # Viral marketing
    "BioAd",
    # Profil soati
    "ProfileClock",
    "ClockFontStyle",
    # Majburiy obuna
    "RequiredChannel",
]
