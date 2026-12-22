"""Pure game rules: no Telegram and no database code."""

import random
import secrets

ELEMENTS = {
    "fire": ("🔥", "آتش"),
    "water": ("💧", "آب"),
    "wind": ("🌪", "باد"),
    "earth": ("🪨", "خاک"),
    "light": ("✨", "نور"),
}
REGIONS = {
    "forest": ("🌲 جنگل زمرد", 1, ("گرگ سایه", "درخت خشمگین")),
    "ruins": ("🏛 ویرانه‌ها", 4, ("نگهبان سنگی", "شبح کتابدار")),
    "abyss": ("🕳 دره‌ی تاریک", 8, ("شوالیه‌ی سقوط‌کرده", "اژدهای جوان")),
}
INTENTS = {
    "hit": "دشمن آماده‌ی یه ضربه‌ی معمولیه",
    "heavy": "⚠️ دشمن داره ضربه‌ی سنگین جمع می‌کنه!",
    "open": "دشمن گاردش رو باز گذاشته",
}
SPELL_COST = 30
POTION_PRICE = 25
MAX_POTIONS = 9


def max_hp(level: int) -> int:
    return 100 + (level - 1) * 12


def xp_needed(level: int) -> int:
    return level * 60


def element_for(grimoire: dict | None) -> str:
    """Reuse an old grimoire's affinity when known, otherwise roll one."""
    old = str((grimoire or {}).get("affinity_key") or (grimoire or {}).get("affinity", ""))
    return old if old in ELEMENTS else secrets.choice(list(ELEMENTS))


def new_intent(rng=random) -> str:
    return rng.choices(("hit", "heavy", "open"), weights=(5, 3, 2))[0]


def new_battle(region: str, level: int, rng=random) -> dict:
    _, min_level, names = REGIONS[region]
    foe = max(level, min_level)
    hp = 45 + foe * 15
    return {
        "id": secrets.token_hex(3), "turn": 0, "region": region,
        "enemy": rng.choice(names), "foe_level": foe,
        "enemy_hp": hp, "enemy_max": hp,
        "hp": max_hp(level), "mana": 100, "intent": new_intent(rng),
    }


def play(battle: dict, action: str, level: int, rng=random) -> tuple[dict, str, str]:
    """Resolve one turn. Returns (battle, log, status: fight|won|lost|fled|refused)."""
    b = dict(battle)
    intent = b["intent"]
    if action == "flee":
        return b, "از نبرد عقب‌نشینی کردی.", "fled"
    if action == "spell" and b["mana"] < SPELL_COST:
        return b, "مانا کافی نیست.", "refused"

    dealt = 0
    if action in ("attack", "spell"):
        base = 14 + level * 3 if action == "attack" else 28 + level * 5
        dealt = base + rng.randint(0, 5)
        if intent == "open":
            dealt = dealt * 3 // 2
        if action == "spell":
            b["mana"] -= SPELL_COST
        else:
            b["mana"] = min(100, b["mana"] + 8)
        log = f"تو {dealt} آسیب زدی."
    elif action == "guard":
        b["mana"] = min(100, b["mana"] + 20)
        log = "گارد گرفتی و مانا جمع کردی."
    elif action == "potion":
        heal = max_hp(level) // 2
        b["hp"] = min(max_hp(level), b["hp"] + heal)
        log = "معجون خوردی و جون گرفتی."
    else:
        raise ValueError(action)

    b["enemy_hp"] = max(0, b["enemy_hp"] - dealt)
    b["turn"] += 1
    if b["enemy_hp"] == 0:
        return b, log, "won"

    taken = {"hit": 8 + b["foe_level"] * 2, "heavy": 24 + b["foe_level"] * 4, "open": 0}[intent]
    if action == "guard":
        taken //= 4
    if taken:
        b["hp"] = max(0, b["hp"] - taken)
        log += f"\n{b['enemy']} {taken} آسیب زد."
    b["intent"] = new_intent(rng)
    return b, log, "lost" if b["hp"] == 0 else "fight"


def reward(level: int, xp: int, foe_level: int) -> tuple[int, int, int, int]:
    """Return (new_level, new_xp, gained_xp, gained_gold)."""
    gained, gold = 20 + foe_level * 8, 10 + foe_level * 4
    xp += gained
    while xp >= xp_needed(level):
        xp -= xp_needed(level)
        level += 1
    return level, xp, gained, gold
