"""Per-dungeon stage profiles: every generated dungeon gets distinct combat pacing."""
from __future__ import annotations


TYPE_RULES = {
    "gauntlet": ("brute", "wave_pressure", 1.05, 1.00),
    "puzzle": ("arcane", "rune_instability", 0.88, 1.12),
    "survival": ("guardian", "attrition", 1.18, 0.92),
    "hunt": ("assassin", "ambush_window", 1.12, 0.96),
    "siege": ("guardian", "fortified_wave", 1.02, 1.20),
    "trial": ("balanced", "affinity_trial", 1.00, 1.05),
    "rift": ("arcane", "rift_surge", 1.15, 1.08),
    "labyrinth": ("assassin", "maze_pressure", 0.96, 1.16),
    "raid": ("guardian", "raid_phase", 1.24, 1.10),
    "expedition": ("brute", "expedition_hazard", 1.08, 0.98),
}

MODIFIER_RULES = {
    "volatile": (1.12, 1.15),
    "sealed": (1.08, 0.92),
    "cursed": (1.16, 1.08),
    "awakened": (1.24, 1.12),
    "flooded": (0.96, 1.18),
    "shifting": (1.06, 1.10),
    "echoing": (1.10, 1.04),
    "overgrown": (1.08, 1.06),
    "fractured": (1.14, 1.14),
    "endless": (1.20, 1.20),
}


def build_stage_profile(dungeon: dict, stage: int) -> dict:
    """Return deterministic enemy stats and mechanic tags for a dungeon stage."""
    style, mechanic, type_hp, type_attack = TYPE_RULES[dungeon["type"]]
    modifier_hp, modifier_attack = MODIFIER_RULES[dungeon["modifier"]]
    tier = int(dungeon["tier"])
    index = int(dungeon["index"])
    stage = max(1, int(stage))
    base_hp = 42 + tier * 24 + (index % 17) * 3 + stage * 9
    base_attack = int(dungeon["hazard_damage"]) + stage * 2
    return {
        "stage": stage,
        "mechanic": mechanic,
        "enemy_style": style,
        "enemy_hp": max(1, int(base_hp * type_hp * modifier_hp)),
        "enemy_attack": max(1, int(base_attack * type_attack * modifier_attack)),
        "hazard_damage": max(1, int(dungeon["hazard_damage"] * modifier_attack)),
        "modifier": dungeon["modifier"],
    }
