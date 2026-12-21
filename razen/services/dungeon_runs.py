"""Persistent staged runs for all generated dungeons."""
from datetime import UTC, datetime

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from razen.data.content_catalog import boss_by_id, dungeon_by_id
from razen.data.endgame import EQUIPMENT
from razen.data.spells import SPELLS
from razen.domain.boss_combat import resolve_boss_round
from razen.domain.combat import resolve_turn
from razen.domain.operations import equipment_bonuses, equipped_item_effects


class DungeonRunService:
    def __init__(self, database):
        self.runs = database["dungeon_runs"]
        self.players = database["players"]
        self.inventory = database["player_inventory"]

    async def ensure_indexes(self) -> None:
        await self.runs.create_index(
            [("telegram_id", 1), ("status", 1)], unique=True,
            partialFilterExpression={"status": "active"},
        )
        await self.runs.create_index([("status", 1), ("updated_at", -1)])

    async def start(self, telegram_id: int, dungeon_id: str) -> tuple[str, dict | None]:
        data = dungeon_by_id(dungeon_id)
        player = await self.players.find_one({"telegram_id": telegram_id})
        if player is None:
            return "no_character", None
        if data is None:
            return "unknown_dungeon", None
        if int(player.get("level", 1)) < data["min_level"]:
            return "level_low", data
        current = await self.runs.find_one({"telegram_id": telegram_id, "status": "active"})
        if current:
            return "run_exists", current
        spent = await self.players.update_one(
            {"telegram_id": telegram_id, "energy": {"$gte": data["energy_cost"]}},
            {"$inc": {"energy": -data["energy_cost"]}},
        )
        if spent.modified_count != 1:
            return "energy_low", data
        boss = boss_by_id(data["boss_id"])
        stats = dict(player.get("stats", {}))
        for stat, bonus in equipment_bonuses(player.get("equipment", {}), EQUIPMENT).items():
            stats[stat] = stats.get(stat, 0) + bonus
        run = {
            "telegram_id": telegram_id, "dungeon_id": dungeon_id, "dungeon": data,
            "boss": boss, "stage": 1, "stage_hp": 35 + data["tier"] * 22,
            "boss_hp": boss["hp"], "boss_phase": False,
            "player_hp": int(stats.get("hp", 100)), "player_mana": int(stats.get("mana", 100)),
            "turn": 0, "revision": 0, "status": "active",
            "created_at": datetime.now(UTC), "updated_at": datetime.now(UTC),
        }
        try:
            await self.runs.insert_one(run)
        except DuplicateKeyError:
            await self.players.update_one({"telegram_id": telegram_id}, {"$inc": {"energy": data["energy_cost"]}})
            current = await self.runs.find_one({"telegram_id": telegram_id, "status": "active"})
            return "run_exists", current
        return "started", run

    async def act(self, telegram_id: int, action: str, spell_key: str | None = None
                  ) -> tuple[str, dict | None]:
        run = await self.runs.find_one({"telegram_id": telegram_id, "status": "active"})
        player = await self.players.find_one({"telegram_id": telegram_id})
        if run is None or player is None:
            return "no_run", None
        spell = SPELLS.get(spell_key) if spell_key else None
        if action == "spell":
            if spell is None or spell["affinity"] != (player.get("grimoire") or {}).get("affinity") \
                    or spell["level"] > int(player.get("level", 1)):
                return "unknown_spell", run
        stats = dict(player.get("stats", {}))
        for stat, bonus in equipment_bonuses(player.get("equipment", {}), EQUIPMENT).items():
            stats[stat] = stats.get(stat, 0) + bonus
        effects = equipped_item_effects(player.get("equipment", {}), EQUIPMENT)
        turn = int(run.get("turn", 0)) + 1
        boss_phase = bool(run["boss_phase"])
        stage = int(run["stage"])
        if boss_phase:
            result = resolve_boss_round(
                boss=run["boss"], boss_hp=int(run["boss_hp"]),
                player_hp=int(run["player_hp"]), player_mana=int(run["player_mana"]),
                strength=int(stats.get("strength", 10)), defense=int(stats.get("defense", 10)),
                action=action, turn=turn, spell=spell,
            )
            if result["message"] == "low_mana":
                return "low_mana", run
            boss_hp = result["boss_hp"]
            player_hp = result["player_hp"]
            mana = result["player_mana"]
            status = "cleared" if result["message"] == "victory" else (
                "lost" if result["message"] == "defeat" else "active")
            stage_hp = int(run["stage_hp"])
            boss_skill = result["boss_skill"]
        else:
            style = {
                "puzzle": "arcane", "survival": "guardian", "hunt": "brute",
                "siege": "brute", "rift": "arcane", "raid": "guardian",
            }.get(run["dungeon"]["type"], "balanced")
            result = resolve_turn(
                action=action, player_hp=int(run["player_hp"]),
                player_mana=int(run["player_mana"]), enemy_hp=int(run["stage_hp"]),
                strength=int(stats.get("strength", 10)), defense=int(stats.get("defense", 10)),
                spell=spell, enemy_attack=int(run["dungeon"]["hazard_damage"]),
                enemy_style=style, turn_number=turn, gear_effects=effects,
            )
            if result.message_key == "low_mana":
                return "low_mana", run
            player_hp, mana, stage_hp = result.player_hp, result.player_mana, result.enemy_hp
            boss_hp = int(run["boss_hp"])
            status = "lost" if player_hp <= 0 else "active"
            boss_skill = run.get("last_boss_skill", "—")
        else:
            style = {
                "puzzle": "arcane", "survival": "guardian", "hunt": "brute",
                "siege": "brute", "rift": "arcane", "raid": "guardian",
            }.get(run["dungeon"]["type"], "balanced")
            result = resolve_turn(
                action=action, player_hp=int(run["player_hp"]),
                player_mana=int(run["player_mana"]), enemy_hp=int(run["stage_hp"]),
                strength=int(stats.get("strength", 10)), defense=int(stats.get("defense", 10)),
                spell=spell, enemy_attack=int(run["dungeon"]["hazard_damage"]),
                enemy_style=style, turn_number=turn, gear_effects=effects,
            )
            if result.message_key == "low_mana":
                return "low_mana", run
            player_hp, mana, stage_hp = result.player_hp, result.player_mana, result.enemy_hp
            boss_hp = int(run["boss_hp"])
            status = "lost" if player_hp <= 0 else "active"
            boss_skill = run.get("last_boss_skill", "—")
            if stage_hp <= 0 and status == "active":
                if stage >= int(run["dungeon"]["stages"]):
                    boss_phase = True
                else:
                    stage += 1
                    stage_hp = 35 + int(run["dungeon"]["tier"]) * 22
        revision = int(run.get("revision", 0))
        update = {
            "$set": {
                "stage": stage, "stage_hp": stage_hp, "boss_hp": boss_hp,
                "boss_phase": boss_phase, "player_hp": player_hp,
                "player_mana": mana, "turn": turn, "status": status,
                "last_boss_skill": boss_skill, "updated_at": datetime.now(UTC),
            },
            "$inc": {"revision": 1},
        }
        saved = await self.runs.find_one_and_update(
            {"_id": run["_id"], "revision": revision, "status": "active"}, update
        )
        if saved is None:
            return "battle_conflict", None
        updated = await self.runs.find_one({"_id": run["_id"]})
        if status == "cleared":
            reward_key = f"dungeon_runs.{run['_id']}"
            reward = await self.players.update_one(
                {"telegram_id": telegram_id, reward_key: {"$ne": True}},
                {"$inc": {"experience": int(run["dungeon"]["reward_xp"]),
                          "gold": int(run["dungeon"]["reward_gold"])},
                 "$set": {reward_key: True}},
            )
            if reward.matched_count == 1:
                await self.inventory.update_one(
                    {"telegram_id": telegram_id},
                    {"$setOnInsert": {"created_at": datetime.now(UTC)},
                     "$inc": {f"items.{run['dungeon']['reward_material']}":
                              int(run["dungeon"]["reward_quantity"])}},
                    upsert=True,
                )
        return status, updated
