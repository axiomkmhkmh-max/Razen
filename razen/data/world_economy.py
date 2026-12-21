"""Static, versioned data for exploration, dungeons and the starter economy."""

REGIONS = {
    "central": {"fa": "قلمرو مرکزی", "en": "Central Kingdom", "resource": "mana_crystal", "amount": 1},
    "forest": {"fa": "جنگل زمرد", "en": "Emerald Forest", "resource": "living_herb", "amount": 2},
    "ruins": {"fa": "ویرانه‌های باستانی", "en": "Ancient Ruins", "resource": "ancient_shard", "amount": 1},
}

DUNGEONS = {
    "emerald_trial": {
        "fa": "آزمون جنگل زمرد", "en": "Emerald Forest Trial",
        "region": "forest", "min_level": 2, "energy_cost": 10,
        "xp": 80, "gold": 35, "drops": {"living_herb": 3, "mana_crystal": 1},
    },
    "ancient_vault": {
        "fa": "خزانه باستانی", "en": "Ancient Vault",
        "region": "ruins", "min_level": 5, "energy_cost": 20,
        "xp": 160, "gold": 80, "drops": {"ancient_shard": 2, "mana_crystal": 2},
    },
}

RECIPES = {
    "mana_potion": {
        "fa": "معجون مانا", "en": "Mana Potion",
        "cost": {"living_herb": 2, "mana_crystal": 1},
        "output": {"mana_potion": 1},
    },
    "reinforced_core": {
        "fa": "هسته تقویت‌شده", "en": "Reinforced Core",
        "cost": {"ancient_shard": 3, "mana_crystal": 2},
        "output": {"reinforced_core": 1},
    },
}

ITEM_NAMES = {
    "mana_crystal": ("کریستال مانا", "Mana Crystal"),
    "living_herb": ("گیاه زنده", "Living Herb"),
    "ancient_shard": ("تکه باستانی", "Ancient Shard"),
    "mana_potion": ("معجون مانا", "Mana Potion"),
    "reinforced_core": ("هسته تقویت‌شده", "Reinforced Core"),
}
