"""Deterministic, compact catalogues for RAZEN's large-scale content.

The catalogue is generated from stable identifiers; it does not allocate 20,000
item documents at startup. Every generated entry has combat/economy metadata.
"""

RANKS = ("common", "uncommon", "rare", "epic", "legendary", "mythic", "relic", "royal", "ancient", "arcane")
RANKS_FA = ("معمولی", "نامعمول", "کمیاب", "حماسی", "افسانه‌ای", "اسطوره‌ای", "یادگار", "شاهانه", "باستانی", "غایی")
SLOTS_FA = ("سلاح", "زره", "انگشتر", "گردنبند", "کفش", "کانون جادو", "یادگار", "شنل", "دستکش", "کمربند")
FAMILIES_FA = ("اخگر", "مد", "تندباد", "سنگ", "طوفان", "شکوفه", "خلأ", "تابان", "یخ", "جادو",
               "زهر", "آهن", "روح", "پژواک", "گرانش", "خورشیدی", "قمری", "بلور", "رون", "اختری")
RANK_MULTIPLIERS = (1.0, 1.12, 1.28, 1.5, 1.85, 2.25, 2.8, 3.4, 4.1, 5.0)
SLOTS = ("weapon", "armor", "ring", "amulet", "boots", "focus", "relic", "cloak", "gloves", "belt")
FAMILIES = (
    "ember", "tide", "gale", "stone", "storm", "bloom", "void", "radiant",
    "frost", "arcane", "venom", "iron", "spirit", "echo", "gravity", "solar",
    "lunar", "crystal", "rune", "astral",
)
MATERIALS = (
    "mana_crystal", "living_herb", "ancient_shard", "ember_ore", "frost_silk",
    "storm_core", "void_dust", "sun_fragment", "moonstone", "spirit_thread",
)
BIOMES = ("emerald", "ashen", "frozen", "sunken", "hollow", "crystal", "storm", "ancient", "astral", "cursed")
BOSS_ARCHETYPES = (
    ("colossus", "Colossus", "غول پیکر", "brute", 1.35),
    ("arcanist", "Arcanist", "جادوگر اعظم", "arcane", 1.0),
    ("warden", "Warden", "نگهبان", "guardian", 0.9),
    ("assassin", "Assassin", "قاتل سایه", "assassin", 0.82),
    ("devourer", "Devourer", "بلعنده", "drain", 1.12),
    ("stormcaller", "Stormcaller", "فراخوان رعد", "elemental", 1.05),
    ("necromancer", "Necromancer", "فرمانروای مردگان", "summoner", 0.96),
    ("behemoth", "Behemoth", "هیولای عظیم", "brute", 1.5),
    ("oracle", "Oracle", "پیشگوی کهن", "control", 0.88),
    ("dragon", "Dragon", "اژدهای باستانی", "dragon", 1.42),
)
BOSS_TITLES = ("of Cinders", "of the Deep", "of Ruin", "of Silence", "of the Eclipse",
               "of Thorns", "of Glass", "of Tempests", "of the Rift", "of Eternity")
DUNGEON_TYPES = ("gauntlet", "puzzle", "survival", "hunt", "siege", "trial", "rift", "labyrinth", "raid", "expedition")
DUNGEON_MODIFIERS = ("volatile", "sealed", "cursed", "awakened", "flooded", "shifting", "echoing", "overgrown", "fractured", "endless")
ITEM_EFFECTS = ("lifesteal", "mana_surge", "thorns", "critical", "barrier", "haste", "burn", "freeze", "focus", "regen")


def _numbered_id(prefix: str, index: int) -> str:
    return f"{prefix}_{index:04d}"


def boss_by_id(boss_id: str) -> dict | None:
    try:
        index = int(boss_id.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        return None
    if not 1 <= index <= 400 or boss_id != _numbered_id("boss", index):
        return None
    archetype = BOSS_ARCHETYPES[(index - 1) % len(BOSS_ARCHETYPES)]
    tier = (index - 1) // 40
    biome = BIOMES[(index - 1) // 40]
    title = BOSS_TITLES[((index - 1) // 10) % len(BOSS_TITLES)]
    variant = ((index - 1) // 10) % 4
    hp = int((850 + tier * 520 + (index % 10) * 115 + variant * 75) * archetype[4])
    attack = int((24 + tier * 13 + (index % 10) * 3 + variant * 4) * archetype[4])
    ability_kinds = {
        "brute": ("damage", "burst", "guard", "execute"),
        "arcane": ("damage", "burst", "debuff", "drain"),
        "guardian": ("guard", "counter", "heal", "damage"),
        "assassin": ("bleed", "execute", "poison", "damage"),
        "drain": ("drain", "debuff", "heal", "burst"),
        "elemental": ("burst", "burn", "stun", "damage"),
        "summoner": ("summon", "debuff", "drain", "burst"),
        "dragon": ("burn", "fear", "execute", "burst"),
        "control": ("stun", "debuff", "guard", "drain"),
    }
    base_kinds = ability_kinds.get(archetype[3], ("damage", "burst", "guard", "debuff"))
    kinds = base_kinds[variant:] + base_kinds[:variant]
    skill_scales = tuple(scale * (1 + variant * 0.06) for scale in (1.0, 1.65, 0.72, 1.28))
    cooldowns = (2, 4, 5, 3)
    skills = [
        {
            "id": f"{archetype[0]}_{index}_ability_{slot + 1}",
            "name": f"{archetype[1]} {kind.replace('_', ' ').title()} #{index:03d}",
            "kind": kind,
            "power": max(1, int(attack * skill_scales[slot])),
            "cooldown": cooldowns[slot],
        }
        for slot, kind in enumerate(kinds)
    ]
    return {
        "id": boss_id, "index": index, "name_en": f"{archetype[1]} {title} #{index:03d}",
        "name_fa": f"{archetype[2]} {('در ' + biome)} شماره {index:03d}",
        "biome": biome, "archetype": archetype[0], "ai_style": archetype[3],
        "tier": tier + 1, "level": 5 + tier * 12 + index % 8,
        "hp": hp, "attack": attack, "defense": 8 + tier * 6 + index % 7,
        "skills": skills, "enrage_turn": 8 + tier,
        "reward_xp": 90 + tier * 75 + index * 2,
        "reward_gold": 35 + tier * 42 + index,
        "drop_item": _numbered_id("item", ((index * 47 - 1) % 20000) + 1),
    }


def dungeon_by_id(dungeon_id: str) -> dict | None:
    try:
        index = int(dungeon_id.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        return None
    if not 1 <= index <= 1000 or dungeon_id != _numbered_id("dungeon", index):
        return None
    type_key = DUNGEON_TYPES[(index - 1) % len(DUNGEON_TYPES)]
    modifier = DUNGEON_MODIFIERS[((index - 1) // 10) % len(DUNGEON_MODIFIERS)]
    biome = BIOMES[((index - 1) // 100) % len(BIOMES)]
    tier = (index - 1) // 100 + 1
    stages = 3 + (index % 4)
    return {
        "id": dungeon_id, "index": index, "name_en": f"{modifier.title()} {biome.title()} {type_key.title()} #{index:04d}",
        "name_fa": f"سیاه‌چال {biome} {modifier} شماره {index:04d}", "type": type_key, "modifier": modifier,
        "biome": biome, "tier": tier, "min_level": 2 + tier * 8 + index % 5,
        "energy_cost": 8 + tier * 4, "stages": stages,
        "mechanics": {
            "gauntlet": ["wave_combat", "elite_gate", "final_guardian"],
            "puzzle": ["rune_order", "memory_lock", "guardian_test"],
            "survival": ["attrition", "resource_cache", "last_stand"],
            "hunt": ["track_clues", "ambush", "prey_boss"],
            "siege": ["barrier_break", "defense_wave", "core_destroy"],
            "trial": ["element_check", "skill_check", "champion"],
            "rift": ["unstable_floor", "rift_choice", "rift_keeper"],
            "labyrinth": ["branching_paths", "trap_room", "maze_core"],
            "raid": ["multi_phase_boss", "team_roles", "enrage_check"],
            "expedition": ["scavenge", "hazard_route", "extraction"],
        }[type_key],
        "hazard_damage": 5 + tier * 7 + index % 9,
        "reward_xp": 70 + tier * 95 + index % 31,
        "reward_gold": 25 + tier * 48 + index % 23,
        "reward_material": MATERIALS[index % len(MATERIALS)],
        "reward_quantity": 1 + tier + index % 3,
        "boss_id": _numbered_id("boss", ((index * 13 - 1) % 400) + 1),
    }


def item_by_id(item_id: str) -> dict | None:
    try:
        index = int(item_id.rsplit("_", 1)[1])
    except (ValueError, IndexError):
        return None
    if not 1 <= index <= 20000 or item_id != _numbered_id("item", index):
        return None
    n = index - 1
    family = FAMILIES[n % 20]
    material = MATERIALS[(n // 20) % 10]
    rank_index = (n // 200) % 10
    slot = SLOTS[(n // 2000) % 10]
    level = 1 + rank_index * 10 + ((n // 2000) % 10) * 2
    # The 20,000 unique ids cover 20 families × 10 materials × 10 ranks × 10 slots.
    multiplier = RANK_MULTIPLIERS[rank_index]
    base = 4 + (index % 17)
    stat = {"weapon": "strength", "armor": "defense", "ring": "critical",
            "amulet": "mana", "boots": "speed", "focus": "magic_power",
            "relic": "reputation", "cloak": "evasion", "gloves": "accuracy",
            "belt": "hp"}[slot]
    stat_value = int(base * multiplier) + level
    effect_power = int((3 + index % 9) * multiplier)
    normalized_power = (stat_value + effect_power * 1.5) / multiplier
    return {
        "id": item_id,
        "name_en": f"{RANKS[rank_index].title()} {family.title()} {slot.title()} #{index:05d}",
        "name_fa": f"{RANKS_FA[rank_index]} {FAMILIES_FA[n % 20]} {SLOTS_FA[(n // 2000) % 10]} شماره {index:05d}",
        "family": family, "material": material, "rank": RANKS[rank_index],
        "rank_index": rank_index, "slot": slot, "level": level,
        "stats": {stat: stat_value},
        "effect": ITEM_EFFECTS[(index - 1) % len(ITEM_EFFECTS)],
        "effect_power": effect_power,
        "sell_value": max(1, round(normalized_power * 5 + rank_index * 18)),
        "craft_cost": (
            {"mana_crystal": 3 + rank_index * 3}
            if material == "mana_crystal"
            else {material: 2 + rank_index * 2, "mana_crystal": 1 + rank_index}
        ),
    }


def catalogue_counts() -> dict[str, int]:
    return {"bosses": 400, "dungeons": 1000, "items": 20000}


def list_catalogue(kind: str, offset: int = 0, limit: int = 20) -> list[dict]:
    maximum = {"boss": 400, "dungeon": 1000, "item": 20000}.get(kind)
    if maximum is None:
        return []
    start = max(0, min(offset, maximum))
    per_call_cap = 400 if kind == "boss" else 1000 if kind == "dungeon" else 100
    end = max(start, min(start + max(0, min(limit, per_call_cap)), maximum))
    getter = {"boss": boss_by_id, "dungeon": dungeon_by_id, "item": item_by_id}[kind]
    return [getter(_numbered_id(kind, i)) for i in range(start + 1, end + 1)]
