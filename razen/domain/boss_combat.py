"""Turn-based boss encounter engine used by all generated boss profiles."""
from __future__ import annotations

import secrets


def resolve_boss_round(*, boss: dict, boss_hp: int, player_hp: int, player_mana: int,
                       strength: int, defense: int, action: str, turn: int,
                       spell: dict | None = None, gear_effects: list[dict] | None = None,
                       critical: int = 0, speed: int = 0, magic_power: int = 0,
                       evasion: int = 0, accuracy: int = 0, max_hp: int | None = None) -> dict:
    if action not in {"strike", "guard", "dodge", "spell"}:
        raise ValueError("Unsupported boss-fight action")
    if min(boss_hp, player_hp, player_mana) < 0:
        raise ValueError("Combat resources cannot be negative")

    player_damage = 0
    mana = player_mana
    if action == "strike":
        player_damage = max(4, strength + accuracy // 3 + secrets.randbelow(8))
    elif action == "spell":
        if spell is None:
            raise ValueError("A spell is required")
        cost = int(spell["mana"])
        if mana < cost:
            return {"boss_hp": boss_hp, "player_hp": player_hp, "player_mana": mana,
                    "damage": 0, "boss_skill": "none", "message": "low_mana", "phase": 1}
        mana -= cost
        if spell["kind"] == "heal":
            player_hp = min(max_hp or (100 + strength * 2), player_hp + int(spell["power"]))
        elif spell["kind"] == "attack":
            player_damage = int(spell["power"]) + strength // 3 + magic_power + secrets.randbelow(7)
        else:
            action = "guard"

    if boss_hp <= 0:
        return {"boss_hp": 0, "player_hp": player_hp, "player_mana": mana,
                "damage": 0, "boss_skill": "none", "message": "victory", "phase": 2}

    phase = 2 if boss_hp * 2 <= int(boss["hp"]) else 1
    eligible = [
        candidate for candidate in boss["skills"]
        if turn % max(1, int(candidate["cooldown"])) == 0
    ]
    skill = max(eligible, key=lambda candidate: int(candidate["cooldown"])) if eligible else {
        "id": "basic_attack", "kind": "damage", "power": int(boss["attack"]), "cooldown": 1
    }

    effects = gear_effects or []
    if player_damage and critical > 0 and secrets.randbelow(100) < min(40, critical):
        player_damage = int(player_damage * 1.5)
    if player_damage:
        for gear in effects:
            effect = gear.get("effect")
            power = max(0, int(gear.get("power", 0)))
            if effect == "critical" and secrets.randbelow(100) < min(35, power + critical):
                player_damage = int(player_damage * 1.5)
            elif effect in {"haste", "focus"}:
                player_damage += max(1, player_damage * power // 100)
            elif effect == "burn":
                player_damage += max(1, power)
            elif effect == "freeze" and secrets.randbelow(100) < min(40, power):
                skill = {"id": "frozen", "kind": "guard", "power": 0, "cooldown": 1}
        if phase == 2:
            player_damage = int(player_damage * 1.2)
    if skill["kind"] in {"guard", "fear", "stun"}:
        reduction = {"guard": 0.55, "fear": 0.72, "stun": 0.8}[skill["kind"]]
        player_damage = int(player_damage * reduction)
    boss_hp = max(0, boss_hp - max(0, player_damage - int(boss["defense"] * 0.25)))

    incoming = int(skill["power"])
    if skill["kind"] == "heal":
        boss_hp = min(int(boss["hp"]), boss_hp + max(1, incoming))
        incoming = max(1, int(boss["attack"] * 0.45))
    elif skill["kind"] in {"execute", "burst"}:
        incoming = int(incoming * (1.3 if skill["kind"] == "execute" else 1.15))
    elif skill["kind"] in {"bleed", "poison", "burn"}:
        incoming = int(incoming * 1.12)
    elif skill["kind"] == "drain":
        incoming = int(incoming * 0.9)
        mana = max(0, mana - max(1, incoming // 6))
    elif skill["kind"] == "debuff":
        mana = max(0, mana - max(1, incoming // 8))
    elif skill["kind"] == "summon":
        incoming = int(incoming * 1.15)
    elif skill["kind"] == "stun":
        incoming = int(incoming * 0.8)
    elif skill["kind"] == "counter":
        incoming += max(1, player_damage // 4)
    if phase == 2:
        incoming = int(incoming * 1.25)
    if turn >= int(boss["enrage_turn"]):
        incoming = int(incoming * 1.35)
    for gear in effects:
        if gear.get("effect") in {"barrier", "thorns"}:
            incoming = max(1, incoming - int(gear.get("power", 0)))
    if action == "guard":
        incoming = max(1, incoming // 3)
    elif action == "dodge":
        incoming = max(1, incoming // 2)
    player_hp = max(0, player_hp - max(1, incoming - max(0, evasion // 2) - max(0, speed // 4))) if boss_hp > 0 else player_hp
    for gear in effects:
        if gear.get("effect") == "lifesteal":
            player_hp = min(max_hp or (100 + strength * 2), player_hp + player_damage * int(gear.get("power", 0)) // 100)
        elif gear.get("effect") == "thorns" and boss_hp > 0:
            boss_hp = max(0, boss_hp - int(gear.get("power", 0)))
    for gear in effects:
        if gear.get("effect") == "regen":
            player_hp = min(max_hp or (100 + strength * 2), player_hp + int(gear.get("power", 0)))
        elif gear.get("effect") == "mana_surge":
            mana += int(gear.get("power", 0))

    return {
        "boss_hp": boss_hp, "player_hp": player_hp, "player_mana": mana,
        "damage": player_damage, "boss_skill": skill["id"],
        "message": "victory" if boss_hp <= 0 else "defeat" if player_hp <= 0 else "turn",
        "phase": phase,
    }
