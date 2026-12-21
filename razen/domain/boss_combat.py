"""Turn-based boss encounter engine used by all generated boss profiles."""
from __future__ import annotations

import secrets


def resolve_boss_round(*, boss: dict, boss_hp: int, player_hp: int, player_mana: int,
                       strength: int, defense: int, action: str, turn: int,
                       spell: dict | None = None) -> dict:
    if action not in {"strike", "guard", "dodge", "spell"}:
        raise ValueError("Unsupported boss-fight action")
    if min(boss_hp, player_hp, player_mana) < 0:
        raise ValueError("Combat resources cannot be negative")

    player_damage = 0
    mana = player_mana
    if action == "strike":
        player_damage = max(4, strength + secrets.randbelow(8))
    elif action == "spell":
        if spell is None:
            raise ValueError("A spell is required")
        cost = int(spell["mana"])
        if mana < cost:
            return {"boss_hp": boss_hp, "player_hp": player_hp, "player_mana": mana,
                    "damage": 0, "boss_skill": "none", "message": "low_mana", "phase": 1}
        mana -= cost
        if spell["kind"] == "heal":
            player_hp = min(100 + strength * 2, player_hp + int(spell["power"]))
        elif spell["kind"] == "attack":
            player_damage = int(spell["power"]) + strength // 3 + secrets.randbelow(7)
        else:
            action = "guard"

    if boss_hp <= 0:
        return {"boss_hp": 0, "player_hp": player_hp, "player_mana": mana,
                "damage": 0, "boss_skill": "none", "message": "victory", "phase": 2}

    phase = 2 if boss_hp * 2 <= int(boss["hp"]) else 1
    skill = boss["skills"][(turn - 1) % len(boss["skills"])]
    if turn % max(1, int(skill["cooldown"])) != 0:
        skill = {"id": "basic_attack", "kind": "damage", "power": int(boss["attack"]), "cooldown": 1}

    if phase == 2:
        player_damage = int(player_damage * 1.2)
    if skill["kind"] == "guard":
        player_damage = int(player_damage * 0.6)
    boss_hp = max(0, boss_hp - max(0, player_damage - int(boss["defense"] * 0.25)))

    incoming = int(skill["power"])
    if phase == 2:
        incoming = int(incoming * 1.25)
    if turn >= int(boss["enrage_turn"]):
        incoming = int(incoming * 1.35)
    if action == "guard":
        incoming = max(1, incoming // 3)
    elif action == "dodge":
        incoming = max(1, incoming // 2)
    if skill["kind"] == "debuff":
        mana = max(0, mana - max(1, incoming // 8))
    elif skill["kind"] == "summon":
        incoming = int(incoming * 1.15)
    player_hp = max(0, player_hp - incoming) if boss_hp > 0 else player_hp

    return {
        "boss_hp": boss_hp, "player_hp": player_hp, "player_mana": mana,
        "damage": player_damage, "boss_skill": skill["id"],
        "message": "victory" if boss_hp <= 0 else "defeat" if player_hp <= 0 else "turn",
        "phase": phase,
    }
