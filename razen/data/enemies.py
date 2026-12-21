"""Level-banded encounter templates used by the server-side battle selector."""

ENEMIES = {
    "rogue_mage": {"fa": "جادوگر یاغی", "en": "Rogue Mage", "min_level": 1,
                   "hp": 105, "attack": 12, "style": "arcane", "xp": 45, "gold": 12},
    "forest_beast": {"fa": "درنده جنگل", "en": "Forest Beast", "min_level": 4,
                     "hp": 190, "attack": 19, "style": "brute", "xp": 95, "gold": 28},
    "ancient_guardian": {"fa": "نگهبان باستانی", "en": "Ancient Guardian", "min_level": 8,
                         "hp": 340, "attack": 27, "style": "guardian", "xp": 180, "gold": 65},
}
