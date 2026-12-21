"""Grimoire rarity and affinity tables for the first playable release."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GrimoireRarity:
    key: str
    display_fa: str
    display_en: str
    weight: int
    power_factor: float


# Weights are relative, not percentages. The server samples once per character.
# Five-leaf is a special narrative-tier result and deliberately extremely rare.
RARITIES = (
    GrimoireRarity("one_leaf", "یک‌برگ", "One-leaf", 8, 0.92),
    GrimoireRarity("two_leaf", "دوبرگ", "Two-leaf", 18, 0.97),
    GrimoireRarity("three_leaf", "سه‌برگ", "Three-leaf", 65, 1.0),
    GrimoireRarity("four_leaf", "چهاربرگ", "Four-leaf", 8, 1.12),
    GrimoireRarity("five_leaf", "پنج‌برگ", "Five-leaf", 1, 1.18),
)

MAGIC_AFFINITIES = (
    ("fire", "جادوی آتش", "Fire Magic"),
    ("water", "جادوی آب", "Water Magic"),
    ("wind", "جادوی باد", "Wind Magic"),
    ("earth", "جادوی زمین", "Earth Magic"),
    ("lightning", "جادوی برق", "Lightning Magic"),
    ("plant", "جادوی گیاه", "Plant Magic"),
    ("creation", "جادوی آفرینش", "Creation Magic"),
    ("reinforcement", "جادوی تقویتی", "Reinforcement Magic"),
)
