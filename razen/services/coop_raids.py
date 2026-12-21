"""Persistent, role-based cooperative raid sessions."""
from datetime import UTC, datetime, timedelta

from bson import ObjectId
from pymongo import ReturnDocument

from razen.data.content_catalog import boss_by_id
from razen.domain.coop import ROLES, resolve_raid_round


class CoopRaidService:
    def __init__(self, database):
        self.raids = database["coop_raids"]
        self.players = database["players"]
        self.inventory = database["player_inventory"]

    async def ensure_indexes(self):
        await self.raids.create_index([("expires_at", 1)], expireAfterSeconds=0)
        await self.raids.create_index(
            [("leader_id", 1)], unique=True,
            partialFilterExpression={"status": "open"},
        )

    @staticmethod
    def _id(value):
        try:
            return ObjectId(value)
        except (TypeError, ValueError):
            return None

    async def create(self, leader_id: int, boss_id: str):
        boss = boss_by_id(boss_id)
        if not boss or await self.players.find_one({"telegram_id": leader_id}) is None:
            return "invalid", None
        now = datetime.now(UTC)
        raid = {"boss_id": boss_id, "boss": boss, "leader_id": leader_id,
                "members": {str(leader_id): "tank"}, "actions": {},
                "boss_hp": boss["hp"], "party_hp": 100, "shield": 0,
                "round": 0, "status": "open", "created_at": now,
                "expires_at": now + timedelta(hours=2)}
        try:
            result = await self.raids.insert_one(raid)
        except Exception as exc:
            if exc.__class__.__name__ == "DuplicateKeyError":
                return "conflict", None
            raise
        raid["_id"] = result.inserted_id
        return "created", raid

    async def join(self, raid_id: str, player_id: int, role: str):
        oid = self._id(raid_id)
        if oid is None or role not in ROLES:
            return "invalid", None
        if await self.players.find_one({"telegram_id": player_id}) is None:
            return "invalid", None
        result = await self.raids.find_one_and_update(
            {"_id": oid, "status": "open", f"members.{player_id}": {"$exists": False},
             "$expr": {"$lt": [{"$size": {"$objectToArray": "$members"}}, 5]}},
            {"$set": {f"members.{player_id}": role}},
            return_document=ReturnDocument.AFTER,
        )
        if result:
            return "joined", result
        current = await self.raids.find_one({"_id": oid, "status": "open"})
        return ("full_or_joined" if current else "missing"), current

    async def act(self, raid_id: str, player_id: int, action: str):
        oid = self._id(raid_id)
        if oid is None or action not in {"strike", "guard", "heal", "mark"}:
            return "invalid", None
        raid = await self.raids.find_one({"_id": oid, "status": "open"})
        if not raid or str(player_id) not in raid["members"]:
            return "missing", None
        result = await self.raids.update_one(
            {"_id": oid, "status": "open", "round": raid["round"],
             f"actions.{player_id}": {"$exists": False}},
            {"$set": {f"actions.{player_id}": action}},
        )
        if not result.modified_count:
            return "already_acted", await self.raids.find_one({"_id": oid})
        raid = await self.raids.find_one({"_id": oid})
        if set(raid["actions"]) != set(raid["members"]):
            return "action_saved", raid
        outcome = resolve_raid_round(raid["actions"], raid["members"],
                                     raid["boss_hp"], raid["party_hp"], raid["shield"])
        next_party_hp = min(100, max(0, raid["party_hp"] - outcome.incoming_damage + outcome.healing))
        status = "cleared" if outcome.damage >= raid["boss_hp"] else (
            "lost" if next_party_hp <= 0 else "open")
        updated = await self.raids.find_one_and_update(
            {"_id": oid, "status": "open", "round": raid["round"],
             "actions": raid["actions"]},
            {"$set": {"boss_hp": max(0, raid["boss_hp"] - outcome.damage),
                      "party_hp": next_party_hp,
                      "shield": outcome.shield, "actions": {},
                      "status": status, "updated_at": datetime.now(UTC)},
             "$inc": {"round": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if updated and updated["status"] == "cleared":
            await self._distribute_rewards(updated)
        return ("round_resolved" if updated else "conflict"), updated

    async def _distribute_rewards(self, raid: dict) -> None:
        raid_key = str(raid["_id"])
        boss = raid["boss"]
        for player_key in raid["members"]:
            player_id = int(player_key)
            await self.players.update_one(
                {"telegram_id": player_id, f"coop_raid_rewards.{raid_key}": {"$ne": True}},
                {"$inc": {"experience": int(boss.get("reward_xp", 0)),
                          "gold": int(boss.get("reward_gold", 0))},
                 "$set": {f"coop_raid_rewards.{raid_key}": True}},
            )
            await self.inventory.update_one(
                {"telegram_id": player_id},
                {"$setOnInsert": {"created_at": datetime.now(UTC)}},
                upsert=True,
            )
            await self.inventory.update_one(
                {"telegram_id": player_id,
                 f"coop_raid_reward_claims.{raid_key}.drop": {"$ne": True}},
                {"$inc": {f"items.{boss['drop_item']}": 1},
                 "$set": {f"coop_raid_reward_claims.{raid_key}.drop": True}},
            )

    async def status(self, raid_id: str, player_id: int) -> dict | None:
        oid = self._id(raid_id)
        if oid is None:
            return None
        raid = await self.raids.find_one({"_id": oid, "members." + str(player_id): {"$exists": True}})
        if raid and raid["status"] == "cleared":
            await self._distribute_rewards(raid)
        return raid
