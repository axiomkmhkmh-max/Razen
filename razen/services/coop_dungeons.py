"""Persistent cooperative dungeon expeditions with role-based round resolution."""
from datetime import UTC, datetime, timedelta

from bson import ObjectId
from pymongo import ReturnDocument

from razen.data.content_catalog import boss_by_id, dungeon_by_id
from razen.domain.coop import ROLES, resolve_raid_round


class CoopDungeonService:
    def __init__(self, database):
        self.runs = database["coop_dungeon_runs"]
        self.players = database["players"]
        self.inventory = database["player_inventory"]

    async def ensure_indexes(self):
        await self.runs.create_index(
            [("leader_id", 1)], unique=True,
            partialFilterExpression={"status": "open"},
        )
        await self.runs.create_index([("expires_at", 1)], expireAfterSeconds=0)

    @staticmethod
    def _id(value):
        try:
            return ObjectId(value)
        except (TypeError, ValueError):
            return None

    async def create(self, leader_id: int, dungeon_id: str):
        dungeon = dungeon_by_id(dungeon_id)
        player = await self.players.find_one({"telegram_id": leader_id})
        if player is None:
            return "no_character", None
        if dungeon is None:
            return "unknown_dungeon", None
        if int(player.get("level", 1)) < dungeon["min_level"]:
            return "level_low", None
        spent = await self.players.update_one(
            {"telegram_id": leader_id, "energy": {"$gte": dungeon["energy_cost"]}},
            {"$inc": {"energy": -dungeon["energy_cost"]}},
        )
        if not spent.modified_count:
            return "energy_low", None
        boss = boss_by_id(dungeon["boss_id"])
        now = datetime.now(UTC)
        run = {
            "dungeon_id": dungeon_id, "dungeon": dungeon, "boss": boss,
            "leader_id": leader_id, "members": {str(leader_id): "tank"},
            "actions": {}, "stage": 1, "stages": dungeon["stages"],
            "stage_hp": 120 + dungeon["tier"] * 45, "boss_hp": boss["hp"],
            "boss_phase": False, "party_hp": 100, "shield": 0,
            "round": 0, "status": "open", "created_at": now,
            "expires_at": now + timedelta(hours=3),
        }
        try:
            result = await self.runs.insert_one(run)
        except Exception as exc:
            await self.players.update_one(
                {"telegram_id": leader_id}, {"$inc": {"energy": dungeon["energy_cost"]}}
            )
            if exc.__class__.__name__ == "DuplicateKeyError":
                return "run_exists", await self.runs.find_one(
                    {"leader_id": leader_id, "status": "open"}
                )
            raise
        run["_id"] = result.inserted_id
        return "created", run

    async def join(self, run_id: str, player_id: int, role: str):
        oid = self._id(run_id)
        if oid is None or role not in ROLES:
            return "invalid", None
        if await self.players.find_one({"telegram_id": player_id}) is None:
            return "no_character", None
        result = await self.runs.find_one_and_update(
            {"_id": oid, "status": "open", f"members.{player_id}": {"$exists": False},
             "$expr": {"$lt": [{"$size": {"$objectToArray": "$members"}}, 5]}},
            {"$set": {f"members.{player_id}": role}},
            return_document=ReturnDocument.AFTER,
        )
        if result:
            return "joined", result
        current = await self.runs.find_one({"_id": oid, "status": "open"})
        return ("full_or_joined" if current else "missing"), current

    async def act(self, run_id: str, player_id: int, action: str):
        oid = self._id(run_id)
        if oid is None or action not in {"strike", "guard", "heal", "mark"}:
            return "invalid", None
        run = await self.runs.find_one({"_id": oid, "status": "open"})
        if not run or str(player_id) not in run["members"]:
            return "missing", None
        result = await self.runs.update_one(
            {"_id": oid, "status": "open", "round": run["round"],
             f"actions.{player_id}": {"$exists": False}},
            {"$set": {f"actions.{player_id}": action}},
        )
        if not result.modified_count:
            return "already_acted", await self.runs.find_one({"_id": oid})
        run = await self.runs.find_one({"_id": oid})
        if set(run["actions"]) != set(run["members"]):
            return "action_saved", run

        target_hp = int(run["boss_hp"] if run["boss_phase"] else run["stage_hp"])
        outcome = resolve_raid_round(
            run["actions"], run["members"], target_hp,
            run["party_hp"], run["shield"],
        )
        party_hp = min(100, max(0, run["party_hp"] - outcome.incoming_damage + outcome.healing))
        stage = int(run["stage"])
        stage_hp = int(run["stage_hp"])
        boss_hp = int(run["boss_hp"])
        boss_phase = bool(run["boss_phase"])
        if boss_phase:
            boss_hp = max(0, boss_hp - outcome.damage)
            status = "cleared" if boss_hp == 0 else "open"
        else:
            stage_hp = max(0, stage_hp - outcome.damage)
            status = "open"
            if stage_hp == 0:
                if stage >= int(run["stages"]):
                    boss_phase = True
                else:
                    stage += 1
                    stage_hp = 120 + int(run["dungeon"]["tier"]) * 45 + stage * 20
        if party_hp <= 0 and status == "open":
            status = "lost"

        updated = await self.runs.find_one_and_update(
            {"_id": oid, "status": "open", "round": run["round"],
             "actions": run["actions"]},
            {"$set": {"stage": stage, "stage_hp": stage_hp, "boss_hp": boss_hp,
                      "boss_phase": boss_phase, "party_hp": party_hp,
                      "shield": outcome.shield, "actions": {}, "status": status,
                      "updated_at": datetime.now(UTC)},
             "$inc": {"round": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if updated and updated["status"] == "cleared":
            await self._distribute_rewards(updated)
        return ("round_resolved" if updated else "conflict"), updated

    async def _distribute_rewards(self, run: dict):
        token = str(run["_id"])
        dungeon = run["dungeon"]
        for player_key in run["members"]:
            player_id = int(player_key)
            await self.players.update_one(
                {"telegram_id": player_id, f"coop_dungeon_rewards.{token}": {"$ne": True}},
                {"$inc": {"experience": int(dungeon["reward_xp"]),
                          "gold": int(dungeon["reward_gold"])},
                 "$set": {f"coop_dungeon_rewards.{token}": True}},
            )
            await self.inventory.update_one(
                {"telegram_id": player_id},
                {"$setOnInsert": {"created_at": datetime.now(UTC)}},
                upsert=True,
            )
            await self.inventory.update_one(
                {"telegram_id": player_id,
                 f"coop_dungeon_reward_claims.{token}.material": {"$ne": True}},
                {"$inc": {f"items.{dungeon['reward_material']}":
                          int(dungeon["reward_quantity"])},
                 "$set": {f"coop_dungeon_reward_claims.{token}.material": True}},
            )

    async def status(self, run_id: str, player_id: int):
        oid = self._id(run_id)
        if oid is None:
            return None
        run = await self.runs.find_one(
            {"_id": oid, "members." + str(player_id): {"$exists": True}}
        )
        if run and run["status"] == "cleared":
            await self._distribute_rewards(run)
        return run
