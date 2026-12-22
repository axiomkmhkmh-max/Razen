"""Pure rules for catalogue items, dungeons, bosses and energy."""

import secrets

from razen.data import content_catalog as catalog

SLOT_NAMES = dict(zip(catalog.SLOTS, catalog.SLOTS_FA, strict=True))
OFFENSE = ("weapon", "ring", "focus", "gloves", "relic")
STARS = {7: 5, 8: 10, 9: 15}
MAX_ITEMS = 100
MAX_ENERGY = 100
REGEN = 180  # seconds per energy point
PAGE = 6
BIOMES = dict(zip(catalog.BIOMES, (
    "زمرد", "خاکستر", "یخ‌زده", "غرق‌شده", "تهی", "بلور", "طوفان", "باستان", "ستاره‌ها",
    "نفرین‌شده"), strict=True))
MINIONS = ("سرباز الماس", "جادوگر یاغی", "شیطان کوچک", "غول سنگی", "گرگ جادویی")


def item_id(slot: int, rank: int, number: int) -> str:
    return f"item_{slot * 2000 + rank * 200 + number + 1:05d}" if False else (
        f"item_{slot * 2000 + rank * 200 + number + 1:04d}")


def need_level(item: dict) -> int:
    return 1 + item["rank_index"] * 3


def power(item: dict) -> int:
    return item["rank_index"] + 1


def prices(item: dict) -> dict[str, int]:
    """Shop prices per currency. A missing currency means it is not sold that way."""
    rank = item["rank_index"]
    out = {}
    if rank <= 6:
        out["gold"] = 60 * (rank + 1) ** 2
    if 4 <= rank <= 8:
        out["rzn"] = 10 * (rank - 2)
    if rank in STARS:
        out["stars"] = STARS[rank]
    return out


def sell_price(item: dict) -> int:
    return 15 * (item["rank_index"] + 1) ** 2


def bonus(equipped: dict) -> tuple[int, int]:
    """Return (extra damage %, damage reduction %) for the equipped items."""
    items = [catalog.item_by_id(i) for i in equipped.values()]
    attack = sum(power(i) for i in items if i["slot"] in OFFENSE)
    defense = sum(power(i) for i in items if i["slot"] not in OFFENSE) // 2
    return attack, defense


def drop(tier: int) -> str:
    rank = min(9, max(0, tier - 1))
    return item_id(secrets.randbelow(10), rank, secrets.randbelow(200))


def tier_level(tier: int) -> int:
    return 1 + (tier - 1) * 3


def boss(index: int) -> dict:
    b = catalog.boss_by_id(f"boss_{index:04d}")
    archetype = catalog.BOSS_ARCHETYPES[(index - 1) % len(catalog.BOSS_ARCHETYPES)]
    foe = tier_level(b["tier"]) + 1
    return b | {
        "title": f"{archetype[2]} {BIOMES[b['biome']]} #{index}",
        "foe": foe, "battle_hp": int((45 + foe * 15) * 2.5 * archetype[4])}


def dungeon(index: int) -> dict:
    d = catalog.dungeon_by_id(f"dungeon_{index:04d}")
    return d | {"title": f"سیاه‌چال {BIOMES[d['biome']]} #{index}",
                "need": tier_level(d["tier"]), "cost": 10 + d["tier"] * 2,
                "gold": d["reward_gold"] // 2}


def energy(v2: dict, now: float) -> tuple[int, float]:
    """Return the current energy and the timestamp it counts from."""
    stored, at = v2.get("energy", MAX_ENERGY), v2.get("energy_at", now)
    gained = int((now - at) // REGEN)
    current = min(MAX_ENERGY, stored + gained)
    return current, now if current >= MAX_ENERGY else at + gained * REGEN
