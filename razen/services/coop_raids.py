"""Persistent, role-based cooperative raid sessions."""
from datetime import UTC, datetime, timedelta

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from razen.data.content_catalog import boss_by_id
from razen.domain.coop import ROLES, resolve_raid_round


class CoopRaidService:
    def __init__(self, database):
        self.raids = database["coop_raids"]
        self.players = database["players"]

    async def ensure_indexes(self):
        await self.raids.create_index([("status", 1), ("expires_at", 1)])
        await self.raids.create_index([("leader_id", 1), ("status", 1)])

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
        except DuplicateKeyError:
            return "conflict", None
        raid["_id"] = result.inserted_id
        return "created", raid

    async def join(self, raid_id: str, player_id: int, role: str):
        if role not in ROLES or await self.players.find_one({"telegram_id": player_id}) is None:
            return "invalid", None
        raid = await self.raids.find_one({"_id": raid_id, "status": "open"})
        if not raid:
            return "missing", None
        if str(player_id) in raid["members"] or len(raid["members"]) >= 5:
            return "full_or_joined", raid
        result = await self.raids.update_one(
            {"_id": raid_id, "status": "open", f"members.{player_id}": {"$exists": False},
             "member_count": {"$lt": 5}},
            {"$set": {f"members.{player_id}": role}, "$inc": {"member_count": 1}},
        )
        if result.modified_count:
            return "joined", await self.raids.find_one({"_id": raid_id})
        # Backward-compatible count is derived when the first member joins.
        return "conflict", await self.raids.find_one({"_id": raid_id})

    async def act(self, raid_id: str, player_id: int, action: str):
        if action not in {"strike", "guard", "heal", "mark"}:
            return "invalid", None
        raid = await self.raids.find_one({"_id": raid_id, "status": "open"})
        if not raid or str(player_id) not in raid["members"]:
            return "missing", None
        result = await self.raids.update_one(
            {"_id": raid_id, "status": "open", f"actions.{player_id}": {"$exists": False}},
            {"$set": {f"actions.{player_id}": action}},
        )
        if not result.modified_count:
            return "already_acted", raid
        raid = await self.raids.find_one({"_id": raid_id})
        if set(raid["actions"]) != set(raid["members"]):
            return "action_saved", raid
        outcome = resolve_raid_round(raid["actions"], raid["members"],
                                     raid["boss_hp"], raid["party_hp"], raid["shield"])
        status = "cleared" if outcome.damage >= raid["boss_hp"] else "open"
        updated = await self.raids.find_one_and_update(
            {"_id": raid_id, "status": "open", "round": raid["round"]},
            {"$set": {"boss_hp": max(0, raid["boss_hp"] - outcome.damage),
                      "party_hp": min(100, raid["party_hp"] + outcome.healing),
                      "shield": outcome.shield, "actions": {},
                      "status": status, "updated_at": datetime.now(UTC)},
             "$inc": {"round": 1}},
            return_document=ReturnDocument.AFTER,
        )
        return ("round_resolved" if updated else "conflict"), updated
