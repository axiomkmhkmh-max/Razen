"""Pure rules for anti-abuse limits, equipment and leaderboard ordering."""

from collections.abc import Mapping

from razen.data.content_catalog import item_by_id


def cooldown_seconds(action: str) -> int:
    return {"boss_attack": 8, "gather": 20, "train": 30, "market": 3}.get(action, 2)


def valid_equipment(equipment: Mapping, inventory: Mapping) -> bool:
    cost = equipment.get("cost", {})
    return bool(cost) and all(int(inventory.get(key, 0)) >= int(amount)
                              for key, amount in cost.items())


def equipment_bonuses(equipped: Mapping, catalogue: Mapping) -> dict[str, int]:
    totals: dict[str, int] = {}
    for item_key in equipped.values():
        item = catalogue.get(item_key) or item_by_id(str(item_key))
        if not item:
            continue
        for stat, amount in item.get("stats", {}).items():
            totals[stat] = totals.get(stat, 0) + int(amount)
    return totals


def leaderboard_score(player: Mapping) -> tuple[int, int, int]:
    return (int(player.get("level", 1)), int(player.get("reputation", 0)),
            int(player.get("experience", 0)))


def equipped_item_effects(equipped: Mapping, catalogue: Mapping) -> list[dict]:
    effects = []
    for item_key in equipped.values():
        item = catalogue.get(item_key) or item_by_id(str(item_key))
        if item and item.get("effect"):
            effects.append({"effect": item["effect"], "power": int(item.get("effect_power", 0))})
    return effects
