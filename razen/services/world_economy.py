"""Application service for the shared world and starter player economy."""

from razen.data.world_economy import DUNGEONS, RECIPES, REGIONS
from razen.domain.economy import valid_listing
from razen.repositories.world_economy import WorldEconomyRepository


class WorldEconomyService:
    def __init__(self, repository: WorldEconomyRepository, gameplay, operations=None):
        self.repo = repository
        self.gameplay = gameplay
        self.operations = operations

    async def _event_bonus(self, event_key: str) -> int:
        if self.operations is None:
            return 0
        event = await self.operations.active_event()
        if event and event.get("event_id") == event_key:
            return int(event.get("data", {}).get("bonus_xp", 0))
        return 0

    async def gather(self, telegram_id: int, region: str) -> tuple[str, int, dict | None]:
        player = await self.gameplay.repo.players.find_one({"telegram_id": telegram_id})
        if player is None:
            return "no_character", 0, None
        if region not in REGIONS:
            return "unknown_region", 0, None
        if self.operations is not None and not await self.operations.claim_action(telegram_id, "gather"):
            return "cooldown", 0, player
        data = REGIONS[region]
        amount = await self.repo.collect_region(
            telegram_id, region, data["resource"], data["amount"]
        )
        bonus = await self._event_bonus("mana_surge")
        updated = await self.gameplay.repo.add_experience(telegram_id, 5 + bonus)
        return "gathered", amount, updated

    async def enter_dungeon(self, telegram_id: int, dungeon_key: str) -> tuple[str, dict | None]:
        player = await self.gameplay.repo.players.find_one({"telegram_id": telegram_id})
        dungeon = DUNGEONS.get(dungeon_key)
        if player is None:
            return "no_character", None
        if dungeon is None:
            return "unknown_dungeon", None
        if int(player.get("level", 1)) < dungeon["min_level"]:
            return "level_low", dungeon
        if int(player.get("energy", 100)) < dungeon["energy_cost"]:
            return "energy_low", dungeon
        await self.gameplay.repo.players.update_one(
            {"telegram_id": telegram_id, "energy": {"$exists": False}},
            {"$set": {"energy": 100}},
        )
        result = await self.gameplay.repo.players.update_one(
            {"telegram_id": telegram_id, "energy": {"$gte": dungeon["energy_cost"]}},
            {"$inc": {"energy": -dungeon["energy_cost"]}},
        )
        if result.modified_count != 1:
            return "energy_low", dungeon
        await self.repo.complete_dungeon(
            telegram_id, dungeon_key, dungeon["gold"], dungeon["drops"]
        )
        bonus = await self._event_bonus("dungeon_rush")
        updated = await self.gameplay.repo.add_experience(telegram_id, dungeon["xp"] + bonus)
        return "dungeon_cleared", {"dungeon": dungeon, "player": updated}

    async def craft(self, telegram_id: int, recipe_key: str) -> tuple[str, dict | None]:
        player = await self.gameplay.repo.players.find_one({"telegram_id": telegram_id})
        recipe = RECIPES.get(recipe_key)
        if player is None:
            return "no_character", None
        if recipe is None:
            return "unknown_recipe", None
        if not await self.repo.craft_items(telegram_id, recipe["cost"], recipe["output"]):
            return "materials_low", recipe
        return "crafted", recipe

    async def inventory(self, telegram_id: int) -> tuple[dict | None, dict]:
        player = await self.gameplay.repo.players.find_one({"telegram_id": telegram_id})
        if player is None:
            return None, {}
        return player, await self.repo.inventory_for(telegram_id)

    async def list_item(self, telegram_id: int, item: str, quantity: int,
                        price: int) -> bool:
        if not valid_listing(item, quantity, price):
            return False
        if self.operations is not None and not await self.operations.claim_action(telegram_id, "market"):
            return False
        return await self.repo.create_listing(telegram_id, item, quantity, price) is not None

    async def buy(self, telegram_id: int, listing_id: str) -> bool:
        if self.operations is not None and not await self.operations.claim_action(telegram_id, "market"):
            return False
        return await self.repo.buy_listing(telegram_id, listing_id)

    async def listings(self) -> list[dict]:
        return await self.repo.active_listings()
