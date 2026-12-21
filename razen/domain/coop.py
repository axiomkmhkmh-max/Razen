"""Deterministic cooperative raid and branching-dungeon rules."""
from __future__ import annotations

from dataclasses import dataclass

from razen.data.content_catalog import RANK_MULTIPLIERS

ROLES = {"tank", "healer", "striker", "support"}
ROLE_FA = {"tank": "تانک", "healer": "درمانگر", "striker": "مهاجم", "support": "پشتیبان"}
BRANCHES = {
    "ancient_vault": {
        "start": "sealed_hall",
        "nodes": {
            "sealed_hall": {"prompt": "The vault has three routes.", "choices": {
                "left": ("rune_gallery", "A warding rune protects the party.", "ward"),
                "middle": ("sunken_archive", "The archive reveals a hidden cache.", "cache"),
                "right": ("guardian_path", "A guardian challenges the party.", "combat"),
            }},
            "rune_gallery": {"prompt": "The rune reacts to magic.", "choices": {
                "stabilize": ("vault_core", "The ward weakens the final guardian.", "ward"),
                "overload": ("vault_core", "The party gains treasure but awakens danger.", "risk"),
            }},
            "sunken_archive": {"prompt": "A coded tablet blocks the passage.", "choices": {
                "decipher": ("vault_core", "The tablet grants a supply cache.", "cache"),
                "force": ("vault_core", "The door opens with a cost.", "attrition"),
            }},
            "guardian_path": {"prompt": "The guardian tests resolve.", "choices": {
                "challenge": ("vault_core", "The party earns a combat boon.", "combat"),
                "sneak": ("vault_core", "The party avoids the fight.", "safe"),
            }},
            "vault_core": {"prompt": "The final chamber is open.", "choices": {}},
        },
    },
}


def choose_branch(dungeon_id: str, node_id: str, choice: str) -> dict | None:
    dungeon = BRANCHES.get(dungeon_id)
    node = dungeon["nodes"].get(node_id) if dungeon else None
    outcome = node["choices"].get(choice) if node else None
    if outcome is None:
        return None
    next_node, narrative, modifier = outcome
    return {"node": next_node, "narrative": narrative, "modifier": modifier}


@dataclass(frozen=True)
class RaidResolution:
    damage: int
    healing: int
    shield: int
    threat: int
    incoming_damage: int


def resolve_raid_round(actions: dict[str, str], members: dict[str, str],
                       boss_hp: int, party_hp: int, shield: int = 0) -> RaidResolution:
    """Resolve one party round. actions maps member ids to strike/guard/heal/mark."""
    damage = healing = threat = new_shield = 0
    for member_id, role in members.items():
        action = actions.get(member_id, "guard")
        if action == "strike":
            damage += {"striker": 30, "tank": 12, "healer": 8, "support": 16}[role]
            threat += 8 if role == "tank" else 2
        elif action == "heal" and role == "healer":
            healing += 24
        elif action == "guard" and role == "tank":
            new_shield += 22
            threat += 12
        elif action == "mark" and role == "support":
            damage += 10
            threat += 1
    total_shield = min(100, shield + new_shield)
    boss_pressure = max(0, 18 + len(members) * 4 - threat)
    incoming = max(0, boss_pressure - total_shield)
    remaining_shield = max(0, total_shield - boss_pressure)
    return RaidResolution(min(max(0, boss_hp), damage), min(100, healing),
                          remaining_shield, threat, incoming)


def item_power_budget(item: dict) -> int:
    """Comparable power budget; keeps utility effects priced alongside raw stats."""
    stats = item.get("stats", {})
    raw = sum(max(0, int(v)) * w for v, w in (
        (stats.get("strength", 0), 2), (stats.get("defense", 0), 2),
        (stats.get("hp", 0), 0.25), (stats.get("mana", 0), 0.2),
        (stats.get("speed", 0), 2), (stats.get("magic_power", 0), 2),
        (stats.get("critical", 0), 1.6), (stats.get("evasion", 0), 1.4),
        (stats.get("accuracy", 0), 1.4), (stats.get("reputation", 0), 0.4),
    ))
    utility = max(0, int(item.get("effect_power", 0))) * 1.5
    rank = min(9, max(0, int(item.get("rank_index", 0))))
    return round((raw + utility) / RANK_MULTIPLIERS[rank], 2)
