"""Persistent solo boss fights with optimistic concurrency and idempotent rewards."""
from datetime import UTC, datetime

from pymongo.errors import DuplicateKeyError

from razen.data.content_catalog import boss_by_id
from razen.data.endgame import EQUIPMENT
from razen.data.spells import SPELLS
from razen.domain.boss_combat import resolve_boss_round
from razen.domain.operations import equipment_bonuses, equipped_item_effects


class BossFightService:
    def __init__(self, database):
        self.fights = database["boss_fights"]
        self.players = database["players"]
        self.inventory = database["player_inventory"]

    async def ensure_indexes(self) -> None:
        await self.fights.create_index([("telegram_id", 1), ("status", 1)], unique=True, partialFilterExpression={"status": "active"})
        await self.fights.create_index([("status", 1), ("updated_at", -1)])

    async def start(self, telegram_id: int, boss_id: str) -> tuple[str, dict | None]:
        boss = boss_by_id(boss_id)
        player = await self.players.find_one({"telegram_id": telegram_id})
        if player is None:
            return "no_character", None
        if boss is None:
            return "unknown_boss", None
        if int(player.get("level", 1)) < boss["level"]:
            return "level_low", boss
        current = await self.fights.find_one({"telegram_id": telegram_id, "status": "active"})
        if current:
            return "fight_exists", current
        stats = dict(player.get("stats", {}))
        for stat, bonus in equipment_bonuses(player.get("equipment", {}), EQUIPMENT).items():
            stats[stat] = stats.get(stat, 0) + bonus
        fight = {
            "telegram_id": telegram_id, "boss_id": boss_id, "boss": boss,
            "boss_hp": boss["hp"], "player_hp": int(stats.get("hp", 100)),
            "player_mana": int(stats.get("mana", 100)), "turn": 0,
            "revision": 0, "status": "active", "created_at": datetime.now(UTC),
        }
        try:
            await self.fights.insert_one(fight)
        except DuplicateKeyError:
            current = await self.fights.find_one({"telegram_id": telegram_id})
            return "fight_exists", current
        return "started", fight

    async def act(self, telegram_id: int, action: str, spell_key: str | None = None
                  ) -> tuple[str, dict | None]:
        fight = await self.fights.find_one({"telegram_id": telegram_id, "status": "active"})
        player = await self.players.find_one({"telegram_id": telegram_id})
        if fight is None or player is None:
            return "no_fight", None
        spell = SPELLS.get(spell_key) if spell_key else None
        if action == "spell" and (
            spell is None
            or spell["affinity"] != (player.get("grimoire") or {}).get("affinity")
            or spell["level"] > int(player.get("level", 1))
        ):
            return "unknown_spell", fight
        stats = dict(player.get("stats", {}))
        for stat, bonus in equipment_bonuses(player.get("equipment", {}), EQUIPMENT).items():
            stats[stat] = stats.get(stat, 0) + bonus
        result = resolve_boss_round(
            boss=fight["boss"], boss_hp=int(fight["boss_hp"]),
            player_hp=int(fight["player_hp"]), player_mana=int(fight["player_mana"]),
            strength=int(stats.get("strength", 10)), defense=int(stats.get("defense", 10)),
            action=action, turn=int(fight.get("turn", 0)) + 1, spell=spell,
            gear_effects=equipped_item_effects(player.get("equipment", {}), EQUIPMENT),
            critical=stats.get("critical", 0), speed=stats.get("speed", 0),
            magic_power=stats.get("magic_power", 0), evasion=stats.get("evasion", 0),
            accuracy=stats.get("accuracy", 0), max_hp=stats.get("hp", 100),
        )
        if result["message"] == "low_mana":
            return "low_mana", fight
        status = "defeated" if result["message"] == "victory" else (
            "lost" if result["message"] == "defeat" else "active")
        revision = int(fight.get("revision", 0))
        update = {
            "$set": {
                "boss_hp": result["boss_hp"], "player_hp": result["player_hp"],
                "player_mana": result["player_mana"], "turn": int(fight.get("turn", 0)) + 1,
                "last_boss_skill": result["boss_skill"], "phase": result["phase"],
                "status": status, "updated_at": datetime.now(UTC),
            },
            "$inc": {"revision": 1},
        }
        saved = await self.fights.find_one_and_update(
            {"_id": fight["_id"], "revision": revision, "status": "active"},
            update,
        )
        if saved is None:
            return "battle_conflict", None
        updated = await self.fights.find_one({"_id": fight["_id"]})
        if status == "defeated":
            reward_key = f"boss_fights.{fight['_id']}"
            reward = await self.players.update_one(
                {"telegram_id": telegram_id, reward_key: {"$ne": True}},
                {"$inc": {"experience": int(fight["boss"]["reward_xp"]),
                          "gold": int(fight["boss"]["reward_gold"])},
                 "$set": {reward_key: True}},
            )
            if reward.matched_count == 1:
                await self.inventory.update_one(
                    {"telegram_id": telegram_id},
                    {"$setOnInsert": {"created_at": datetime.now(UTC)},
                     "$inc": {f"items.{fight['boss']['drop_item']}": 1}},
                    upsert=True,
                )
        return status, updated

    async def status(self, telegram_id: int) -> dict | None:
        return await self.fights.find_one({"telegram_id": telegram_id, "status": "active"})
