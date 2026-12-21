"""Persistence for progression, encounters, shared world and squads."""

from datetime import UTC, datetime

from pymongo import ASCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError

from razen.domain.progression import base_stats, calculate_progress


class GameplayRepository:
    def __init__(self, database):
        self.players = database["players"]
        self.battles = database["battles"]
        self.world = database["shared_world"]
        self.squads = database["squads"]

    async def ensure_indexes(self) -> None:
        await self.battles.create_index([("telegram_id", ASCENDING)], unique=True)
        await self.squads.create_index([("name_normalized", ASCENDING)], unique=True)
        await self.squads.create_index([("leader_id", ASCENDING)])

    async def add_experience(self, telegram_id: int, amount: int) -> dict | None:
        for _ in range(8):
            player = await self.players.find_one({"telegram_id": telegram_id})
            if player is None:
                return None
            old_level = int(player.get("level", 1))
            old_xp = int(player.get("experience", 0))
            new_level, new_xp, _ = calculate_progress(old_level, old_xp, amount)
            result = await self.players.update_one(
                {"telegram_id": telegram_id, "level": old_level, "experience": old_xp},
                {"$set": {"level": new_level, "experience": new_xp,
                          "stats": base_stats(new_level), "updated_at": datetime.now(UTC)}},
            )
            if result.modified_count == 1 or (new_level == old_level and new_xp == old_xp):
                return await self.players.find_one({"telegram_id": telegram_id})
        raise RuntimeError("Progression contention; retry the action")

    async def create_battle(self, telegram_id: int, battle: dict) -> bool:
        payload = {key: value for key, value in battle.items() if key != "_id"}
        payload.update({"telegram_id": telegram_id, "revision": 0,
                        "updated_at": datetime.now(UTC)})
        try:
            await self.battles.insert_one(payload)
            return True
        except DuplicateKeyError:
            return False

    async def compare_and_save_battle(self, telegram_id: int, revision: int,
                                      battle: dict) -> bool:
        payload = {key: value for key, value in battle.items()
                   if key not in {"_id", "telegram_id", "revision"}}
        result = await self.battles.update_one(
            {"telegram_id": telegram_id, "revision": revision},
            {"$set": {**payload, "updated_at": datetime.now(UTC)},
             "$inc": {"revision": 1}},
        )
        return result.modified_count == 1

    async def finish_battle(self, telegram_id: int, revision: int) -> bool:
        result = await self.battles.delete_one(
            {"telegram_id": telegram_id, "revision": revision}
        )
        return result.deleted_count == 1

    async def save_battle(self, telegram_id: int, battle: dict | None) -> None:
        if battle is None:
            await self.battles.delete_one({"telegram_id": telegram_id})
        else:
            payload = {key: value for key, value in battle.items() if key != "_id"}
            await self.battles.update_one(
                {"telegram_id": telegram_id},
                {"$set": {**payload, "telegram_id": telegram_id, "updated_at": datetime.now(UTC)}},
                upsert=True,
            )

    async def get_battle(self, telegram_id: int) -> dict | None:
        return await self.battles.find_one({"telegram_id": telegram_id})

    async def explore(self, telegram_id: int, region: str) -> int:
        await self.world.update_one(
            {"_id": "world"},
            {"$setOnInsert": {"created_at": datetime.now(UTC)},
             "$inc": {"explorations": 1, f"regions.{region}": 1}},
            upsert=True,
        )
        return 1

    async def world_state(self) -> dict:
        return await self.world.find_one({"_id": "world"}) or {"explorations": 0, "regions": {}}

    async def create_squad(self, leader_id: int, name: str, normalized: str) -> bool:
        try:
            await self.squads.insert_one({
                "name": name, "name_normalized": normalized, "leader_id": leader_id,
                "members": [leader_id], "created_at": datetime.now(UTC),
                "reputation": 0, "level": 1,
            })
            await self.players.update_one({"telegram_id": leader_id}, {"$set": {"squad": normalized}})
            return True
        except DuplicateKeyError:
            return False

    async def join_squad(self, telegram_id: int, normalized: str) -> bool:
        squad = await self.squads.find_one_and_update(
            {"name_normalized": normalized, "$expr": {"$lt": [{"$size": "$members"}, 5]}},
            {"$addToSet": {"members": telegram_id}},
            return_document=ReturnDocument.AFTER,
        )
        if squad is None or telegram_id not in squad.get("members", []):
            return False
        await self.players.update_one({"telegram_id": telegram_id}, {"$set": {"squad": normalized}})
        return True

    async def get_squad(self, normalized: str) -> dict | None:
        return await self.squads.find_one({"name_normalized": normalized})
