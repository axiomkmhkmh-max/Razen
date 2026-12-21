"""Persistence for world bosses, events, equipment, audit and anti-abuse limits."""

from datetime import UTC, datetime, timedelta

from pymongo import ASCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError


class OperationsRepository:
    def __init__(self, database):
        self.players = database["players"]
        self.inventory = database["player_inventory"]
        self.bosses = database["world_bosses"]
        self.events = database["world_events"]
        self.cooldowns = database["action_cooldowns"]
        self.audit = database["audit_log"]
        self.squads = database["squads"]
        self.world_settings = database["world_settings"]
        self.gift_codes = database["gift_codes"]

    async def ensure_indexes(self) -> None:
        await self.bosses.create_index([("status", ASCENDING), ("updated_at", ASCENDING)])
        await self.events.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
        await self.cooldowns.create_index([("telegram_id", ASCENDING), ("action", ASCENDING)], unique=True)
        await self.audit.create_index([("created_at", ASCENDING)])
        await self.audit.create_index([("telegram_id", ASCENDING), ("action", ASCENDING)])
        await self.gift_codes.create_index([("code", ASCENDING)], unique=True)
        await self.gift_codes.create_index([("active", ASCENDING), ("expires_at", ASCENDING)])

    async def claim_cooldown(self, telegram_id: int, action: str, now: datetime,
                             seconds: int) -> bool:
        key = f"{telegram_id}:{action}"
        try:
            await self.cooldowns.update_one(
                {"_id": key},
                {"$setOnInsert": {"telegram_id": telegram_id, "action": action,
                                  "cooldown_until": now}},
                upsert=True,
            )
        except DuplicateKeyError:
            # Another concurrent request initialized this cooldown record.
            pass
        result = await self.cooldowns.find_one_and_update(
            {"_id": key, "cooldown_until": {"$lte": now}},
            {"$set": {"cooldown_until": now + timedelta(seconds=seconds)}},
            return_document=ReturnDocument.AFTER,
        )
        return result is not None

    async def audit_action(self, telegram_id: int, action: str, outcome: str,
                           metadata: dict | None = None) -> None:
        await self.audit.insert_one({
            "telegram_id": telegram_id, "action": action, "outcome": outcome,
            "metadata": metadata or {}, "created_at": datetime.now(UTC),
        })

    async def get_or_create_boss(self, boss_id: str, data: dict, cycle: str) -> dict:
        document_id = f"{boss_id}:{cycle}"
        await self.bosses.update_one(
            {"_id": document_id},
            {"$setOnInsert": {"boss_id": boss_id, "cycle": cycle, "hp": data["hp"],
                              "max_hp": data["hp"], "status": "active",
                              "contributions": {}, "created_at": datetime.now(UTC)}},
            upsert=True,
        )
        return await self.bosses.find_one({"_id": document_id})

    async def damage_boss(self, boss_document_id: str, telegram_id: int,
                          damage: int) -> dict | None:
        damage = max(0, int(damage))
        result = await self.bosses.find_one_and_update(
            {"_id": boss_document_id, "status": "active", "hp": {"$gt": 0}},
            [{
                "$set": {
                    "hp": {"$subtract": ["$hp", {"$min": [damage, "$hp"]}]},
                    f"contributions.{telegram_id}": {
                        "$add": [
                            {"$ifNull": [f"$contributions.{telegram_id}", 0]},
                            {"$min": [damage, "$hp"]},
                        ]
                    },
                    "updated_at": datetime.now(UTC),
                }
            }],
            return_document=ReturnDocument.AFTER,
        )
        if result is None:
            return None
        if result["hp"] <= 0:
            await self.bosses.update_one(
                {"_id": boss_document_id, "status": "active", "hp": {"$lte": 0}},
                {"$set": {"status": "defeated", "defeated_at": datetime.now(UTC)}},
            )
            result = await self.bosses.find_one({"_id": boss_document_id})
        return result

    async def distribute_boss_rewards(self, boss_document_id: str, drop: str) -> bool:
        boss = await self.bosses.find_one({
            "_id": boss_document_id, "status": "defeated"
        })
        if boss is None:
            return False
        reward_token = boss_document_id.replace(".", "_")
        for player_key, damage in boss.get("contributions", {}).items():
            telegram_id = int(player_key)
            await self.players.update_one(
                {
                    "telegram_id": telegram_id,
                    f"world_boss_rewards.{reward_token}.currency": {"$ne": True},
                },
                {
                    "$inc": {
                        "gold": max(10, int(damage) // 20),
                        "reputation": 5,
                    },
                    "$set": {
                        f"world_boss_rewards.{reward_token}.currency": True,
                    },
                },
            )
            await self.inventory.update_one(
                {"telegram_id": telegram_id},
                {"$setOnInsert": {"created_at": datetime.now(UTC)}},
                upsert=True,
            )
            await self.inventory.update_one(
                {
                    "telegram_id": telegram_id,
                    f"boss_reward_claims.{reward_token}.drop": {"$ne": True},
                },
                {
                    "$inc": {f"items.{drop}": 1},
                    "$set": {f"boss_reward_claims.{reward_token}.drop": True},
                },
            )
        await self.bosses.update_one(
            {"_id": boss_document_id, "status": "defeated"},
            {"$set": {
                "rewards_distributed": True,
                "rewards_distributed_at": datetime.now(UTC),
            }},
        )
        return True

    async def add_squad_reputation(self, squad_name: str, amount: int) -> None:
        await self.squads.update_one(
            {"name_normalized": squad_name},
            {"$inc": {"reputation": amount}},
        )

    async def squad_leaderboard(self, limit: int = 10) -> list[dict]:
        cursor = self.squads.find({}, {"name": 1, "level": 1, "reputation": 1, "members": 1})
        cursor = cursor.sort([("reputation", -1), ("level", -1)]).limit(limit)
        return await cursor.to_list(length=limit)

    async def player_ids(self) -> list[int]:
        cursor = self.players.find({}, {"telegram_id": 1, "_id": 0})
        return [int(row["telegram_id"]) async for row in cursor if row.get("telegram_id")]

    async def set_world_setting(self, key: str, value) -> None:
        await self.world_settings.update_one(
            {"_id": key}, {"$set": {"value": value, "updated_at": datetime.now(UTC)}},
            upsert=True,
        )

    async def get_world_setting(self, key: str, default=None):
        row = await self.world_settings.find_one({"_id": key})
        return row.get("value", default) if row else default

    async def set_player_level(self, telegram_id: int, level: int) -> bool:
        result = await self.players.update_one(
            {"telegram_id": telegram_id},
            {"$set": {"level": level, "updated_at": datetime.now(UTC)}},
        )
        return result.matched_count == 1

    async def admin_metrics(self) -> dict:
        return {
            "players": await self.players.count_documents({}),
            "active_bosses": await self.bosses.count_documents({"status": "active"}),
            "active_events": await self.events.count_documents({"status": "active"}),
            "audit_records": await self.audit.count_documents({}),
        }

    async def active_event(self, now: datetime) -> dict | None:
        return await self.events.find_one({"status": "active", "expires_at": {"$gt": now}})

    async def start_event(self, event_id: str, event: dict, expires_at: datetime) -> None:
        await self.events.update_one(
            {"_id": event_id},
            {"$set": {"event_id": event_id, "data": event, "status": "active",
                      "expires_at": expires_at, "updated_at": datetime.now(UTC)}},
            upsert=True,
        )

    async def equip_item(self, telegram_id: int, item_key: str, slot: str) -> bool:
        inventory = await self.inventory.find_one({"telegram_id": telegram_id}) or {}
        amount = int(inventory.get("items", {}).get(item_key, 0))
        if amount < 1:
            return False
        result = await self.players.update_one(
            {"telegram_id": telegram_id},
            {"$set": {f"equipment.{slot}": item_key, "updated_at": datetime.now(UTC)}},
        )
        return result.matched_count == 1

    async def leaderboard(self, limit: int = 10) -> list[dict]:
        cursor = self.players.find(
            {}, {"name": 1, "level": 1, "experience": 1, "reputation": 1, "squad": 1}
        ).sort([("level", -1), ("reputation", -1), ("experience", -1)]).limit(limit)
        return await cursor.to_list(length=limit)

    async def forge_catalogue_item(self, telegram_id: int, item_key: str,
                                  cost: dict[str, int]) -> bool:
        query = {"telegram_id": telegram_id}
        increments = {f"items.{key}": -int(amount) for key, amount in cost.items()}
        for key, amount in cost.items():
            query[f"items.{key}"] = {"$gte": int(amount)}
        increments[f"items.{item_key}"] = 1
        result = await self.inventory.update_one(query, {"$inc": increments})
        return result.modified_count == 1


    async def grant_tokens(self, telegram_id: int, amount: int) -> bool:
        result = await self.players.update_one(
            {"telegram_id": telegram_id},
            {"$inc": {"tokens": amount}, "$set": {"updated_at": datetime.now(UTC)}},
        )
        return result.matched_count == 1

    async def create_gift_code(self, document: dict) -> bool:
        try:
            await self.gift_codes.insert_one(document)
            return True
        except DuplicateKeyError:
            return False

    async def redeem_gift_code(self, code: str, telegram_id: int, now: datetime) -> dict | None:
        return await self.gift_codes.find_one_and_update(
            {"code": code, "active": True, "$expr": {"$lt": ["$uses", "$max_uses"]},
             "claimed_by": {"$ne": telegram_id},
             "$or": [{"expires_at": None}, {"expires_at": {"$gt": now}}]},
            {"$inc": {"uses": 1}, "$addToSet": {"claimed_by": telegram_id}},
            return_document=ReturnDocument.AFTER,
        )

    async def get_release_version(self) -> str | None:
        current = await self.world_settings.find_one({"_id": "app_version"})
        return str(current["value"]) if current and current.get("value") else None

    async def claim_release_version(self, version: str) -> bool:
        current = await self.world_settings.find_one({"_id": "app_version"})
        now = datetime.now(UTC)
        if current is None:
            try:
                await self.world_settings.insert_one(
                    {"_id": "app_version", "value": version, "updated_at": now}
                )
                return True
            except DuplicateKeyError:
                current = await self.world_settings.find_one({"_id": "app_version"})
        if current and current.get("value") == version:
            return False
        result = await self.world_settings.update_one(
            {"_id": "app_version", "value": current.get("value") if current else None},
            {"$set": {"value": version, "updated_at": now}},
        )
        return result.modified_count == 1
