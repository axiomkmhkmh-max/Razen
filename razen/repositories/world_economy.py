"""Persistence for shared exploration, dungeon runs, inventory and player market."""

from datetime import UTC, datetime

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ASCENDING, ReturnDocument


class WorldEconomyRepository:
    def __init__(self, database):
        self.players = database["players"]
        self.world = database["shared_world"]
        self.inventory = database["player_inventory"]
        self.market = database["market_listings"]

    async def ensure_indexes(self) -> None:
        await self.inventory.create_index([("telegram_id", ASCENDING)], unique=True)
        await self.market.create_index([("status", ASCENDING), ("created_at", ASCENDING)])
        await self.market.create_index([("seller_id", ASCENDING), ("status", ASCENDING)])

    async def initialize_wallet(self, telegram_id: int) -> None:
        await self.players.update_one(
            {"telegram_id": telegram_id, "gold": {"$exists": False}},
            {"$set": {"gold": 100}},
        )
        await self.players.update_one(
            {"telegram_id": telegram_id, "energy": {"$exists": False}},
            {"$set": {"energy": 100}},
        )

    async def inventory_for(self, telegram_id: int) -> dict:
        await self.initialize_wallet(telegram_id)
        doc = await self.inventory.find_one({"telegram_id": telegram_id}) or {}
        return doc.get("items", {})

    async def add_items(self, telegram_id: int, items: dict[str, int]) -> None:
        increments = {f"items.{key}": amount for key, amount in items.items() if amount}
        if increments:
            await self.inventory.update_one(
                {"telegram_id": telegram_id},
                {"$setOnInsert": {"created_at": datetime.now(UTC)}, "$inc": increments},
                upsert=True,
            )

    async def consume_items(self, telegram_id: int, items: dict[str, int]) -> bool:
        query = {"telegram_id": telegram_id}
        query.update({f"items.{key}": {"$gte": amount} for key, amount in items.items()})
        updates = {f"items.{key}": -amount for key, amount in items.items()}
        result = await self.inventory.update_one(query, {"$inc": updates})
        return result.modified_count == 1

    async def craft_items(self, telegram_id: int, costs: dict[str, int],
                          outputs: dict[str, int]) -> bool:
        query = {"telegram_id": telegram_id}
        increments = {}
        for key, amount in costs.items():
            query[f"items.{key}"] = {"$gte": int(amount)}
            increments[f"items.{key}"] = -int(amount)
        for key, amount in outputs.items():
            increments[f"items.{key}"] = increments.get(f"items.{key}", 0) + int(amount)
        result = await self.inventory.update_one(
            query,
            {"$setOnInsert": {"created_at": datetime.now(UTC)}, "$inc": increments},
        )
        return result.modified_count == 1

    async def credit_gold(self, telegram_id: int, amount: int) -> None:
        await self.initialize_wallet(telegram_id)
        await self.players.update_one(
            {"telegram_id": telegram_id},
            {"$inc": {"gold": amount}, "$set": {"updated_at": datetime.now(UTC)}},
        )

    async def spend_gold(self, telegram_id: int, amount: int) -> bool:
        await self.initialize_wallet(telegram_id)
        result = await self.players.update_one(
            {"telegram_id": telegram_id, "gold": {"$gte": amount}},
            {"$inc": {"gold": -amount}, "$set": {"updated_at": datetime.now(UTC)}},
        )
        return result.modified_count == 1

    async def collect_region(self, telegram_id: int, region: str, resource: str, amount: int) -> int:
        await self.add_items(telegram_id, {resource: amount})
        await self.world.update_one(
            {"_id": "world"},
            {"$setOnInsert": {"created_at": datetime.now(UTC)},
             "$inc": {"explorations": 1, f"regions.{region}": 1,
                      f"resources_gathered.{resource}": amount}},
            upsert=True,
        )
        return amount

    async def complete_dungeon(self, telegram_id: int, dungeon: str,
                               gold: int, drops: dict[str, int]) -> None:
        await self.add_items(telegram_id, drops)
        await self.credit_gold(telegram_id, gold)
        await self.world.update_one(
            {"_id": "world"},
            {"$setOnInsert": {"created_at": datetime.now(UTC)},
             "$inc": {"dungeons_cleared": 1, f"dungeons.{dungeon}": 1}},
            upsert=True,
        )

    async def create_listing(self, seller_id: int, item: str, quantity: int,
                             price: int) -> str | None:
        if not await self.consume_items(seller_id, {item: quantity}):
            return None
        try:
            result = await self.market.insert_one({
                "seller_id": seller_id, "item": item, "quantity": quantity,
                "price": price, "status": "active", "created_at": datetime.now(UTC),
            })
        except Exception:
            await self.add_items(seller_id, {item: quantity})
            raise
        return str(result.inserted_id)

    async def buy_listing(self, buyer_id: int, listing_id: str) -> bool:
        try:
            object_id = ObjectId(listing_id)
        except (InvalidId, TypeError):
            return False
        listing = await self.market.find_one_and_update(
            {
                "_id": object_id,
                "$or": [
                    {"status": "active", "seller_id": {"$ne": buyer_id}},
                    {"status": "processing", "buyer_id": buyer_id},
                ],
            },
            {"$set": {"status": "processing", "buyer_id": buyer_id}},
            return_document=ReturnDocument.AFTER,
        )
        if listing is None:
            return False
        await self.initialize_wallet(buyer_id)
        token = str(object_id)
        price = int(listing["price"])
        paid = await self.players.update_one(
            {
                "telegram_id": buyer_id,
                "gold": {"$gte": price},
                f"market_purchases.{token}.paid": {"$ne": True},
            },
            {
                "$inc": {"gold": -price},
                "$set": {f"market_purchases.{token}.paid": True},
            },
        )
        if paid.matched_count != 1:
            buyer = await self.players.find_one({"telegram_id": buyer_id}) or {}
            already_paid = buyer.get("market_purchases", {}).get(token, {}).get("paid") is True
            if not already_paid:
                await self.market.update_one(
                    {"_id": object_id, "status": "processing", "buyer_id": buyer_id},
                    {"$set": {"status": "active"}, "$unset": {"buyer_id": ""}},
                )
                return False
        await self.players.update_one(
            {
                "telegram_id": int(listing["seller_id"]),
                f"market_sales.{token}.credited": {"$ne": True},
            },
            {
                "$inc": {"gold": price},
                "$set": {f"market_sales.{token}.credited": True},
            },
        )
        await self.inventory.update_one(
            {"telegram_id": buyer_id},
            {"$setOnInsert": {"created_at": datetime.now(UTC)}},
            upsert=True,
        )
        await self.inventory.update_one(
            {
                "telegram_id": buyer_id,
                f"market_purchases.{token}.item_received": {"$ne": True},
            },
            {
                "$inc": {f"items.{listing['item']}": int(listing["quantity"])},
                "$set": {f"market_purchases.{token}.item_received": True},
            },
        )
        await self.market.update_one(
            {"_id": object_id, "status": "processing", "buyer_id": buyer_id},
            {"$set": {"status": "sold", "sold_at": datetime.now(UTC)}},
        )
        return True

    async def active_listings(self, limit: int = 10) -> list[dict]:
        cursor = self.market.find({"status": "active"}).sort("created_at", -1).limit(limit)
        return await cursor.to_list(length=limit)
