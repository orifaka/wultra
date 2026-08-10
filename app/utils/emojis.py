# ============================================================
#  app/utils/emojis.py — Telegram Premium / Custom Emojilar
# ============================================================
"""
Bot interfeysi uchun maxsus Telegram Premium Emojilar.
HTML formatida <tg-emoji emoji-id="...">emoji</tg-emoji> ko'rinishida chiqaradi.
"""
from __future__ import annotations

# ── Emojilar xaritasi (ID, Fallback) ──────────────────────────
EMOJI_DATA = {
    "home": ("5465226866321268133", "🏠"),
    "link": ("5271604874419647061", "🔗"),
    "device": ("5407025283456835913", "📱"),
    "star": ("5438496463044752972", "⭐"),
    "crown": ("5217822164362739968", "👑"),
    "gift": ("5199749070830197566", "🎁"),
    "tag": ("5240228673738527951", "🏷️"),
    "clock": ("5386367538735104399", "🕐"),
    "speaker": ("5424818078833715060", "📣"),
    "info": ("5334544901428229844", "ℹ️"),
    "gear": ("5316832430529722441", "⚙️"),
    "phone": ("5467539229468793355", "📞"),
    "mail": ("5253742260054409879", "📩"),
    "keypad": ("5197288647275071607", "📟"),
    "lock_key": ("5330115548900501467", "🔐"),
    "key": ("5316887736823591263", "🔑"),
    "user": ("5453880297164668892", "👤"),
    "badge": ("5445267414562389170", "📛"),
    "trash": ("5264727218734524899", "🗑"),
    "refresh": ("5413610645142642221", "🔄"),
    "stop": ("5246792792516082598", "🛑"),
    "numbers": ("5431456208487716895", "🔢"),
    "art": ("5260547274957672345", "🎨"),
    "dice": ("6325309396083543238", "🎲"),
    "bullet": ("5395444784611480792", "🔹"),
    "memo": ("5445378259078381040", "📝"),
    "pen": ("5443038326535759644", "✍️"),
    "chat": ("5278491193053822590", "💬"),
    "broom": ("5226431245918942763", "🧹"),
    "trophy": ("5453902265922376865", "🏆"),
    "medal": ("5445284980978621387", "🥉"),
    "rocket": ("5453957997418004470", "🚀"),
    "users": ("5350460637182993292", "👥"),
    "target": ("5436040291507247633", "🎯"),
    "party": ("5445353829304387411", "🎉"),
    "card": ("5413879192267805083", "💳"),
    "calendar": ("5438571934210082705", "📅"),
    "lightning": ("5197350061012436657", "⚡"),
    "diamond": ("5416081784641168838", "💎"),
    "green": ("5411225014148014586", "🟢"),
    "red": ("5404727802370999261", "🔴"),
    "hourglass": ("5350626672028697529", "⏳"),
    "check": ("5210952531676504517", "✅"),
    "cross": ("5203993413346680064", "❌"),
    "lock": ("5370599459661045441", "🔒"),
    "chart": ("5352759161945867747", "📊"),
    "globe": ("5447410659077661506", "🌐"),
    "dizzy": ("5469741319330996757", "💫"),
    "warning": ("5447644880824181073", "⚠️"),
    "block": ("5240241223632954241", "🚫"),
    "pin": ("5397782960512444700", "📌"),
    "search": ("5188217332748527444", "🔍"),
    "floppy": ("5197269100878907942", "💾"),
    "disk": ("4974750392916117038", "💿"),
    "desktop": ("5282843764451195532", "🖥"),
    "ping": ("5269563867305879894", "🏓"),
    "yellow": ("5269621084860207213", "🟡"),
}


def em(name: str) -> str:
    """Nomi bo'yicha premium emoji HTML tagini qaytaradi."""
    if name in EMOJI_DATA:
        eid, fallback = EMOJI_DATA[name]
        return f'<tg-emoji emoji-id="{eid}">{fallback}</tg-emoji>'
    return name


# ── Qulay foydalanish uchun o'zgarmaslar (HTML teglari) ────────
E_HOME = em("home")
E_LINK = em("link")
E_DEVICE = em("device")
E_STAR = em("star")
E_CROWN = em("crown")
E_GIFT = em("gift")
E_TAG = em("tag")
E_CLOCK = em("clock")
E_SPEAKER = em("speaker")
E_INFO = em("info")
E_GEAR = em("gear")
E_PHONE = em("phone")
E_MAIL = em("mail")
E_KEYPAD = em("keypad")
E_LOCK_KEY = em("lock_key")
E_KEY = em("key")
E_USER = em("user")
E_BADGE = em("badge")
E_TRASH = em("trash")
E_REFRESH = em("refresh")
E_STOP = em("stop")
E_NUMBERS = em("numbers")
E_ART = em("art")
E_DICE = em("dice")
E_BULLET = em("bullet")
E_MEMO = em("memo")
E_PEN = em("pen")
E_CHAT = em("chat")
E_BROOM = em("broom")
E_TROPHY = em("trophy")
E_MEDAL = em("medal")
E_ROCKET = em("rocket")
E_USERS = em("users")
E_TARGET = em("target")
E_PARTY = em("party")
E_CARD = em("card")
E_CALENDAR = em("calendar")
E_LIGHTNING = em("lightning")
E_DIAMOND = em("diamond")
E_GREEN = em("green")
E_RED = em("red")
E_HOURGLASS = em("hourglass")
E_CHECK = em("check")
E_CROSS = em("cross")
E_LOCK = em("lock")
E_CHART = em("chart")
E_GLOBE = em("globe")
E_DIZZY = em("dizzy")
E_WARNING = em("warning")
E_BLOCK = em("block")
E_PIN = em("pin")
E_SEARCH = em("search")
E_FLOPPY = em("floppy")
E_DISK = em("disk")
E_DESKTOP = em("desktop")
E_PING = em("ping")
E_YELLOW = em("yellow")

def p_em(name: str) -> str:
    """Pyrogram (Userbot) uchun custom emoji HTML tegi: <emoji id="...">fallback</emoji>"""
    if name in EMOJI_DATA:
        eid, fallback = EMOJI_DATA[name]
        return f'<emoji id="{eid}">{fallback}</emoji>'
    return name


# ── Pyrogram Userbot uchun o'zgarmaslar (PE_*) ────────────────
PE_HOME = p_em("home")
PE_LINK = p_em("link")
PE_DEVICE = p_em("device")
PE_STAR = p_em("star")
PE_CROWN = p_em("crown")
PE_GIFT = p_em("gift")
PE_TAG = p_em("tag")
PE_CLOCK = p_em("clock")
PE_SPEAKER = p_em("speaker")
PE_INFO = p_em("info")
PE_GEAR = p_em("gear")
PE_PHONE = p_em("phone")
PE_MAIL = p_em("mail")
PE_KEYPAD = p_em("keypad")
PE_LOCK_KEY = p_em("lock_key")
PE_KEY = p_em("key")
PE_USER = p_em("user")
PE_BADGE = p_em("badge")
PE_TRASH = p_em("trash")
PE_REFRESH = p_em("refresh")
PE_STOP = p_em("stop")
PE_NUMBERS = p_em("numbers")
PE_ART = p_em("art")
PE_DICE = p_em("dice")
PE_BULLET = p_em("bullet")
PE_MEMO = p_em("memo")
PE_PEN = p_em("pen")
PE_CHAT = p_em("chat")
PE_BROOM = p_em("broom")
PE_TROPHY = p_em("trophy")
PE_MEDAL = p_em("medal")
PE_ROCKET = p_em("rocket")
PE_USERS = p_em("users")
PE_TARGET = p_em("target")
PE_PARTY = p_em("party")
PE_CARD = p_em("card")
PE_CALENDAR = p_em("calendar")
PE_LIGHTNING = p_em("lightning")
PE_DIAMOND = p_em("diamond")
PE_GREEN = p_em("green")
PE_RED = p_em("red")
PE_HOURGLASS = p_em("hourglass")
PE_CHECK = p_em("check")
PE_CROSS = p_em("cross")
PE_LOCK = p_em("lock")
PE_CHART = p_em("chart")
PE_GLOBE = p_em("globe")
PE_DIZZY = p_em("dizzy")
PE_WARNING = p_em("warning")
PE_BLOCK = p_em("block")
PE_PIN = p_em("pin")
PE_SEARCH = p_em("search")
PE_FLOPPY = p_em("floppy")
PE_DISK = p_em("disk")
PE_DESKTOP = p_em("desktop")
PE_PING = p_em("ping")
PE_YELLOW = p_em("yellow")

# ── Tugmalar uchun icon_custom_emoji_id o'zgarmaslari ─────────
ID_HOME = EMOJI_DATA["home"][0]
ID_LINK = EMOJI_DATA["link"][0]
ID_DEVICE = EMOJI_DATA["device"][0]
ID_STAR = EMOJI_DATA["star"][0]
ID_CROWN = EMOJI_DATA["crown"][0]
ID_GIFT = EMOJI_DATA["gift"][0]
ID_TAG = EMOJI_DATA["tag"][0]
ID_CLOCK = EMOJI_DATA["clock"][0]
ID_SPEAKER = EMOJI_DATA["speaker"][0]
ID_INFO = EMOJI_DATA["info"][0]
ID_GEAR = EMOJI_DATA["gear"][0]
ID_PHONE = EMOJI_DATA["phone"][0]
ID_MAIL = EMOJI_DATA["mail"][0]
ID_KEYPAD = EMOJI_DATA["keypad"][0]
ID_LOCK_KEY = EMOJI_DATA["lock_key"][0]
ID_KEY = EMOJI_DATA["key"][0]
ID_USER = EMOJI_DATA["user"][0]
ID_BADGE = EMOJI_DATA["badge"][0]
ID_TRASH = EMOJI_DATA["trash"][0]
ID_REFRESH = EMOJI_DATA["refresh"][0]
ID_STOP = EMOJI_DATA["stop"][0]
ID_NUMBERS = EMOJI_DATA["numbers"][0]
ID_ART = EMOJI_DATA["art"][0]
ID_DICE = EMOJI_DATA["dice"][0]
ID_BULLET = EMOJI_DATA["bullet"][0]
ID_MEMO = EMOJI_DATA["memo"][0]
ID_PEN = EMOJI_DATA["pen"][0]
ID_CHAT = EMOJI_DATA["chat"][0]
ID_BROOM = EMOJI_DATA["broom"][0]
ID_TROPHY = EMOJI_DATA["trophy"][0]
ID_MEDAL = EMOJI_DATA["medal"][0]
ID_ROCKET = EMOJI_DATA["rocket"][0]
ID_USERS = EMOJI_DATA["users"][0]
ID_TARGET = EMOJI_DATA["target"][0]
ID_PARTY = EMOJI_DATA["party"][0]
ID_CARD = EMOJI_DATA["card"][0]
ID_CALENDAR = EMOJI_DATA["calendar"][0]
ID_LIGHTNING = EMOJI_DATA["lightning"][0]
ID_DIAMOND = EMOJI_DATA["diamond"][0]
ID_GREEN = EMOJI_DATA["green"][0]
ID_RED = EMOJI_DATA["red"][0]
ID_HOURGLASS = EMOJI_DATA["hourglass"][0]
ID_CHECK = EMOJI_DATA["check"][0]
ID_CROSS = EMOJI_DATA["cross"][0]
ID_LOCK = EMOJI_DATA["lock"][0]
ID_CHART = EMOJI_DATA["chart"][0]
ID_GLOBE = EMOJI_DATA["globe"][0]
ID_DIZZY = EMOJI_DATA["dizzy"][0]
ID_WARNING = EMOJI_DATA["warning"][0]
ID_BLOCK = EMOJI_DATA["block"][0]
ID_PIN = EMOJI_DATA["pin"][0]
ID_SEARCH = EMOJI_DATA["search"][0]
ID_FLOPPY = EMOJI_DATA["floppy"][0]
ID_DISK = EMOJI_DATA["disk"][0]
ID_DESKTOP = EMOJI_DATA["desktop"][0]
ID_PING = EMOJI_DATA["ping"][0]
ID_YELLOW = EMOJI_DATA["yellow"][0]
