"""Pure validation rules for crafting and market listings."""

from razen.data.world_economy import RECIPES


def can_afford(inventory: dict, costs: dict[str, int]) -> bool:
    return all(int(inventory.get(item, 0)) >= amount for item, amount in costs.items())


def recipe_for(key: str) -> dict | None:
    return RECIPES.get(key)


def valid_listing(item: str, quantity: int, price: int) -> bool:
    return bool(item) and 1 <= quantity <= 99 and 1 <= price <= 1_000_000
