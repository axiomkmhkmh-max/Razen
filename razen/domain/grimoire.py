"""Grimoire generation domain rules."""

import secrets
from dataclasses import dataclass

from razen.data.grimoires import MAGIC_AFFINITIES, RARITIES, GrimoireRarity


@dataclass(frozen=True, slots=True)
class GrimoireAward:
    rarity: GrimoireRarity
    affinity_key: str
    affinity_fa: str
    affinity_en: str


def roll_grimoire() -> GrimoireAward:
    """Generate one award using cryptographically strong server-side randomness."""
    rarity = secrets.choice(
        [entry for entry in RARITIES for _ in range(entry.weight)]
    )
    affinity_key, affinity_fa, affinity_en = secrets.choice(MAGIC_AFFINITIES)
    return GrimoireAward(rarity, affinity_key, affinity_fa, affinity_en)
