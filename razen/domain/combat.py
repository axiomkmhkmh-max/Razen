"""Server-authoritative turn resolution for hybrid text combat."""

from dataclasses import dataclass
import secrets


@dataclass(frozen=True, slots=True)
class TurnResult:
    player_hp: int
    enemy_hp: int
    player_mana: int
    message_key: str
    damage: int


def resolve_turn(*, action: str, player_hp: int, player_mana: int,
                 enemy_hp: int, strength: int, defense: int,
                 spell: dict | None = None, guarding: bool = False) -> TurnResult:
    if action not in {"strike", "guard", "spell"}:
        raise ValueError("Unsupported combat action")
    mana = player_mana
    damage = 0
    key = action
    if action == "spell":
        if spell is None:
            raise ValueError("A spell is required")
        cost = int(spell["mana"])
        if mana < cost:
            return TurnResult(player_hp, enemy_hp, mana, "low_mana", 0)
        mana -= cost
        kind = spell["kind"]
        if kind == "attack":
            damage = int(spell["power"]) + strength // 3 + secrets.randbelow(7)
        elif kind == "heal":
            return TurnResult(min(100 + (strength * 2), player_hp + int(spell["power"])), enemy_hp, mana, "healed", 0)
        else:
            guarding = True
            key = "guard"
    elif action == "strike":
        damage = max(5, strength + secrets.randbelow(8))
    if damage:
        enemy_hp = max(0, enemy_hp - damage)
    enemy_hit = max(3, 12 - defense // 5 + secrets.randbelow(8))
    if guarding:
        enemy_hit = max(1, enemy_hit // 3)
    player_hp = max(0, player_hp - enemy_hit)
    return TurnResult(player_hp, enemy_hp, mana, key, damage)
