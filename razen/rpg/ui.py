"""Design system: every panel is a card with the same header, body and buttons."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from razen.rpg import engine

LINE = "━━━━━━━━━━━━"
BACK = [("‹ خانه", "home")]
KINGDOMS = {"clover": "🍀 شبدر", "heart": "💧 قلب", "diamond": "💎 الماس", "spade": "♠️ خاج"}
STYLES = {
    "aggressive": "⚔️ تهاجمی (آسیب بیشتر)",
    "defensive": "🛡 دفاعی (آسیب کمتر می‌گیری)",
    "tactical": "🧠 تاکتیکی (طلسم ارزون‌تر)",
}
# Telegram button colors. First matching callback prefix wins; no match keeps the default.
COLORS = (
    ("danger", ("act:attack:", "act:flee:", "dm:9:", "dq:", "dx", "fin:")),
    ("success", ("reg:ok", "bkbuy:", "bkwbuy", "bkuse:", "act:potion:", "act:guard:",
                 "dfind", "aw:")),
    ("primary", ("map", "resume", "me", "shop", "top", "duel", "bk", "ab:", "dm:",
                 "act:spell:", "reg:region:", "reg:style:")),
)


def color(text: str, data: str) -> str | None:
    if text.startswith("✅"):
        return "success"
    for style, prefixes in COLORS:
        if data.startswith(prefixes):
            return style
    return None


def card(title: str, body: str, *rows: list[tuple[str, str]]):
    keys = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text, callback_data=data, style=color(text, data))
         for text, data in row]
        for row in rows
    ])
    return f"{title}\n{LINE}\n{body}", keys


def bar(value: int, maximum: int) -> str:
    filled = max(0, min(10, -(-value * 10 // maximum)))
    return "▰" * filled + "▱" * (10 - filled)


def element(p: dict) -> tuple[str, str]:
    return engine.ELEMENTS[p["v2"]["element"]]


def home(p: dict, is_admin: bool, note: str = ""):
    level = p.get("level", 1)
    body = (f"{note}\n\n" if note else "") + (
        f"{element(p)[0]} {p.get('name', 'جادوگر')}  •  سطح {level}\n"
        f"{bar(p.get('experience', 0), engine.xp_needed(level))}\n"
        f"💰 {p.get('gold', 0)}   🧪 {p['v2'].get('potions', 0)}"
    )
    fight = ("⚔️ ادامه‌ی نبرد", "resume") if p["v2"].get("battle") else ("🗺 ماجراجویی", "map")
    rows = [[fight], [("👤 شخصیت", "me"), ("🧪 مغازه", "shop")],
            [("🏆 برترین‌ها", "top"), ("❔ راهنما", "help")]]
    if is_admin:
        rows.append([("👑 مدیریت", "adm:home")])
    return card("🍀 RAZEN", body, *rows)


def profile(p: dict):
    level = p.get("level", 1)
    icon, name = element(p)
    body = (
        f"نام: {p.get('name', 'جادوگر')}\n"
        f"پادشاهی: {KINGDOMS.get(p.get('region'), '—')}\n"
        f"سبک: {STYLES.get(p.get('combat_style'), '—')}\n"
        f"جادو: {icon} {name}\n"
        f"سطح: {level}  ({p.get('experience', 0)}/{engine.xp_needed(level)})\n"
        f"بیشینه‌ی جان: {engine.max_hp(level)}"
    )
    return card("👤 شخصیت", body, BACK)


def battle(p: dict, log: str = ""):
    b = p["v2"]["battle"]
    body = (f"{log}\n\n" if log else "") + (
        f"👹 {b['enemy']} • سطح {b['foe_level']}\n"
        f"{bar(b['enemy_hp'], b['enemy_max'])} {b['enemy_hp']}\n\n"
        f"🧙 تو\n{bar(b['hp'], engine.max_hp(p.get('level', 1)))} {b['hp']}\n"
        f"🔷 مانا {b['mana']}\n\n{engine.INTENTS[b['intent']]}"
    )
    tag = f"{b['id']}:{b['turn']}"
    return card(
        "⚔️ نبرد", body,
        [("🗡 حمله", f"act:attack:{tag}"), (f"{element(p)[0]} طلسم", f"act:spell:{tag}")],
        [("🛡 دفاع", f"act:guard:{tag}"),
         (f"🧪 معجون ({p['v2'].get('potions', 0)})", f"act:potion:{tag}")],
        [("🏃 فرار", f"act:flee:{tag}")],
    )
