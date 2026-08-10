# ============================================================
#  app/services/tag_words_service.py — Metka so'zlari xizmati
# ============================================================
from __future__ import annotations

import json
from typing import List

DEFAULT_TAG_WORDS = [
    "Salom",
    "Qalesiz",
    "Yaxshimisiz",
    "Keling",
    "Kimsiz",
    "Ko'rishamiz",
    "Qayerdasiz",
    "Kelilar",
    "Aktiv bo'ling",
    "Gruppaga kiring",
    "Salom do'stim",
    "Xush kelibsiz",
]


def get_user_tag_words(raw_json: str | None) -> List[str]:
    """Foydalanuvchining so'zlar ro'yxatini qaytaradi."""
    if not raw_json:
        return list(DEFAULT_TAG_WORDS)
    try:
        data = json.loads(raw_json)
        if isinstance(data, list) and data:
            return [str(x).strip() for x in data if str(x).strip()]
        return list(DEFAULT_TAG_WORDS)
    except Exception:
        return list(DEFAULT_TAG_WORDS)


def serialize_words(words: List[str]) -> str:
    """So'zlar ro'yxatini JSON formatiga o'tkazadi."""
    clean = []
    seen = set()
    for w in words:
        item = str(w).strip()
        if item and item.lower() not in seen:
            seen.add(item.lower())
            clean.append(item)
    return json.dumps(clean, ensure_ascii=False)


def parse_words_input(text: str) -> List[str]:
    """Foydalanuvchi kiritgan matndan so'zlarni ajratadi."""
    if not text:
        return []
    # Qatorlar yoki vergul bilan ajratish
    raw_items = []
    lines = text.split("\n")
    for line in lines:
        parts = line.split(",")
        for p in parts:
            p_clean = p.strip()
            if p_clean:
                raw_items.append(p_clean)
    return raw_items
