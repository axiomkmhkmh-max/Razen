"""Per-dungeon stage profiles: every generated dungeon gets distinct combat pacing."""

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


def apply_stage_mechanic(*, profile: dict, turn: int, action: str,
                         player_hp: int, player_mana: int, enemy_hp: int,
                         damage: int, spell_power: int = 0) -> dict:
    """Apply the dungeon type's gameplay rule after the base combat exchange."""
    mechanic = profile["mechanic"]
    hazard = int(profile["hazard_damage"])
    hp = int(player_hp)
    mana = int(player_mana)
    foe_hp = int(enemy_hp)
    dealt = max(0, int(damage))

    if mechanic == "attrition" and turn % 3 == 0:
        hp -= max(1, hazard // 3)
    elif mechanic == "rune_instability" and action == "spell":
        mana = max(0, mana - max(1, spell_power // 8))
    elif mechanic == "ambush_window" and action == "dodge":
        foe_hp = max(0, foe_hp - max(1, hazard // 2))
    elif mechanic == "fortified_wave" and action == "strike":
        foe_hp = min(foe_hp + min(12, dealt // 4), foe_hp + 12)
    elif mechanic == "affinity_trial" and action == "spell":
        foe_hp = max(0, foe_hp - max(1, spell_power // 5))
    elif mechanic == "rift_surge" and turn % 4 == 0:
        mana = max(0, mana - max(2, hazard // 4))
    elif mechanic == "maze_pressure" and action not in {"dodge", "guard"}:
        hp -= max(1, hazard // 5)
    elif mechanic == "raid_phase" and turn % 3 == 0:
        hp -= max(1, hazard // 3)
    elif mechanic == "expedition_hazard" and turn % 4 == 0:
        hp -= max(1, hazard // 2)
    elif mechanic == "wave_pressure" and turn % 3 == 0 and foe_hp > 0:
        foe_hp = min(foe_hp + max(1, hazard // 3), foe_hp + 15)

    return {"player_hp": max(0, hp), "player_mana": mana,
            "enemy_hp": max(0, foe_hp)}
