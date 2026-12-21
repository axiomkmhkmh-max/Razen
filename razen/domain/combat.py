"""Server-authoritative turn resolution with persistent tactical effects."""

import secrets
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TurnResult:
    player_hp: int
    enemy_hp: int
    player_mana: int
    message_key: str
    damage: int
    enemy_status: str | None = None
    enemy_status_turns: int = 0


def resolve_turn(*, action: str, player_hp: int, player_mana: int,
                 enemy_hp: int, strength: int, defense: int,
                 spell: dict | None = None, guarding: bool = False,
                 enemy_attack: int = 12, enemy_status: str | None = None,
                 enemy_status_turns: int = 0, enemy_style: str = "balanced",
                 turn_number: int = 1, gear_effects: list[dict] | None = None,
                 critical: int = 0, speed: int = 0, magic_power: int = 0,
                 evasion: int = 0, accuracy: int = 0, max_hp: int | None = None) -> TurnResult:
    if action not in {"strike", "guard", "dodge", "spell"}:
        raise ValueError("Unsupported combat action")
    mana = player_mana
    damage = 0
    key = action
    status = enemy_status
    turns = max(0, enemy_status_turns)

    if status == "burn" and turns:
        enemy_hp = max(0, enemy_hp - 4)
        turns -= 1
        if turns == 0:
            status = None
    stunned = status == "stun" and turns > 0
    if stunned:
        turns -= 1
        if turns == 0:
            status = None

    if action == "spell":
        if spell is None:
            raise ValueError("A spell is required")
        cost = int(spell["mana"])
        if mana < cost:
            return TurnResult(player_hp, enemy_hp, mana, "low_mana", 0, status, turns)
        mana -= cost
        kind = spell["kind"]
        if kind == "attack":
            damage = int(spell["power"]) + strength // 3 + magic_power + secrets.randbelow(7)
            effect = spell.get("effect")
            if effect in {"burn", "stun"}:
                status = effect
                turns = 2 if effect == "burn" else 1
        elif kind == "heal":
            healed = min(max_hp or (100 + strength * 2), player_hp + int(spell["power"]))
            return TurnResult(healed, enemy_hp, mana, "healed", 0, status, turns)
        else:
            guarding = True
            key = "guard"
    elif action == "strike":
        damage = max(5, strength + accuracy // 3 + secrets.randbelow(8))
    elif action == "guard":
        guarding = True
        key = "guard"
    elif action == "dodge":
        key = "dodge"

    effects = gear_effects or []
    if damage:
        for gear in effects:
            effect = gear.get("effect")
            power = max(0, int(gear.get("power", 0)))
            if effect == "critical" and secrets.randbelow(100) < min(35, power + critical):
                damage = int(damage * 1.5)
            elif effect in {"haste", "focus"}:
                damage += max(1, damage * power // 100)
            elif effect == "burn":
                status = "burn"
                turns = max(turns, 2)
            elif effect == "freeze" and secrets.randbelow(100) < min(40, power):
                status = "stun"
                turns = max(turns, 1)
        enemy_hp = max(0, enemy_hp - damage)
        for gear in effects:
            if gear.get("effect") == "lifesteal":
                player_hp = min(max_hp or (100 + strength * 2), player_hp + damage * int(gear.get("power", 0)) // 100)

    for gear in effects:
        if gear.get("effect") == "regen":
            player_hp = min(max_hp or (100 + strength * 2), player_hp + int(gear.get("power", 0)))
        elif gear.get("effect") == "mana_surge":
            mana += int(gear.get("power", 0))

    if enemy_hp <= 0 or stunned:
        return TurnResult(player_hp, enemy_hp, mana, key, damage, status, turns)

    enemy_hit = max(3, enemy_attack - defense // 5 + secrets.randbelow(8))
    if enemy_style == "brute" and turn_number % 3 == 0:
        enemy_hit = int(enemy_hit * 1.5)
    elif enemy_style == "arcane" and turn_number % 3 == 0:
        mana = max(0, mana - 5)
    elif enemy_style == "guardian" and turn_number % 2 == 0:
        enemy_hit = max(1, int(enemy_hit * 0.75))
    for gear in effects:
        if gear.get("effect") in {"barrier", "thorns"}:
            enemy_hit = max(1, enemy_hit - int(gear.get("power", 0)))
    if guarding:
        enemy_hit = max(1, enemy_hit // 3)
    elif action == "dodge":
        enemy_hit = max(1, enemy_hit // 2)
    player_hp = max(0, player_hp - max(1, enemy_hit - max(0, evasion // 2) - max(0, speed // 4)))
    for gear in effects:
        if gear.get("effect") == "thorns":
            enemy_hp = max(0, enemy_hp - int(gear.get("power", 0)))
    return TurnResult(player_hp, enemy_hp, mana, key, damage, status, turns)
