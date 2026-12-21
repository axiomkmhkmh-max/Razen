"""Versioned endgame, equipment and world-event data."""

WORLD_BOSSES = {
    "demon_king": {"fa": "پادشاه شیاطین", "en": "Demon King", "hp": 12000,
                   "attack": 42, "min_level": 12, "xp": 420, "gold": 260,
                   "drop": "demon_core"},
    "ancient_dragon": {"fa": "اژدهای باستانی", "en": "Ancient Dragon", "hp": 18000,
                       "attack": 55, "min_level": 20, "xp": 700, "gold": 420,
                       "drop": "dragon_scale"},
}

EQUIPMENT = {
    "rookie_staff": {"fa": "عصای جادوگر تازه‌کار", "en": "Apprentice Staff",
                     "slot": "weapon", "cost": {"mana_crystal": 3, "living_herb": 2},
                     "stats": {"strength": 3, "mana": 8}},
    "guardian_robe": {"fa": "ردای نگهبان", "en": "Guardian Robe",
                      "slot": "armor", "cost": {"ancient_shard": 3, "living_herb": 3},
                      "stats": {"defense": 5, "hp": 20}},
    "demon_core": {"fa": "هسته شیطان", "en": "Demon Core", "slot": "relic",
                   "cost": {"demon_core": 1}, "stats": {"strength": 8, "mana": 15}},
    "dragon_scale": {"fa": "فلس اژدها", "en": "Dragon Scale", "slot": "relic",
                     "cost": {"dragon_scale": 1}, "stats": {"defense": 10, "hp": 40}},
}

WORLD_EVENTS = {
    "mana_surge": {"fa": "خیزش مانا", "en": "Mana Surge",
                   "description_fa": "گردش مانا در قلمرو افزایش یافته است.",
                   "description_en": "Mana currents are surging across the kingdom.",
                   "duration_hours": 6, "bonus_xp": 15},
    "dungeon_rush": {"fa": "یورش سیاه‌چال‌ها", "en": "Dungeon Rush",
                     "description_fa": "پاداش پاک‌سازی سیاه‌چال‌ها افزایش یافته است.",
                     "description_en": "Dungeon clear rewards are increased.",
                     "duration_hours": 6, "bonus_xp": 25},
}
