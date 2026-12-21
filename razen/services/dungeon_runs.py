"""Persistent staged runs for all generated dungeons."""
from datetime import UTC, datetime

from pymongo.errors import DuplicateKeyError

from razen.data.content_catalog import boss_by_id, dungeon_by_id
from razen.data.endgame import EQUIPMENT
from razen.data.spells import SPELLS
from razen.domain.boss_combat import resolve_boss_round
from razen.domain.combat import resolve_turn
from razen.domain.coop import choose_branch
from razen.domain.dungeon_mechanics import apply_stage_mechanic, build_stage_profile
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
        stage_profile = build_stage_profile(data, 1)
        run = {
            "telegram_id": telegram_id, "dungeon_id": dungeon_id, "dungeon": data,
            "boss": boss, "stage": 1, "stage_hp": stage_profile["enemy_hp"],
            "stage_profile": stage_profile,
            "boss_hp": boss["hp"], "boss_phase": False,
            "player_hp": int(stats.get("hp", 100)), "player_mana": int(stats.get("mana", 100)),
            "turn": 0, "revision": 0, "status": "active",
            "branch_node": "sealed_hall" if data["type"] in {"labyrinth", "puzzle"} else None,
            "branch_history": [], "branch_modifier": None,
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
        if action == "spell" and (
            spell is None
            or spell["affinity"] != (player.get("grimoire") or {}).get("affinity")
            or spell["level"] > int(player.get("level", 1))
        ):
            return "unknown_spell", run
        stats = dict(player.get("stats", {}))
        for stat, bonus in equipment_bonuses(player.get("equipment", {}), EQUIPMENT).items():
            stats[stat] = stats.get(stat, 0) + bonus
        effects = equipped_item_effects(player.get("equipment", {}), EQUIPMENT)
        turn = int(run.get("turn", 0)) + 1
        boss_phase = bool(run["boss_phase"])
        stage = int(run["stage"])
        stage_hp = int(run["stage_hp"])
        boss_hp = int(run["boss_hp"])
        boss_skill = run.get("last_boss_skill", "—")

        if boss_phase:
            result = resolve_boss_round(
                boss=run["boss"], boss_hp=boss_hp,
                player_hp=int(run["player_hp"]), player_mana=int(run["player_mana"]),
                strength=int(stats.get("strength", 10)), defense=int(stats.get("defense", 10)),
                action=action, turn=turn, spell=spell, gear_effects=effects, critical=stats.get("critical", 0),
                speed=stats.get("speed", 0), magic_power=stats.get("magic_power", 0),
                evasion=stats.get("evasion", 0), accuracy=stats.get("accuracy", 0),
                max_hp=stats.get("hp", 100),
            )
            if result["message"] == "low_mana":
                return "low_mana", run
            boss_hp = result["boss_hp"]
            player_hp = result["player_hp"]
            mana = result["player_mana"]
            boss_skill = result["boss_skill"]
            status = "cleared" if result["message"] == "victory" else (
                "lost" if result["message"] == "defeat" else "active")
        else:
            stage_profile = run.get("stage_profile") or build_stage_profile(run["dungeon"], stage)
            result = resolve_turn(
                action=action, player_hp=int(run["player_hp"]),
                player_mana=int(run["player_mana"]), enemy_hp=stage_hp,
                strength=int(stats.get("strength", 10)), defense=int(stats.get("defense", 10)),
                spell=spell, enemy_attack=int(stage_profile["enemy_attack"]),
                enemy_style=stage_profile["enemy_style"], turn_number=turn, gear_effects=effects,
                critical=stats.get("critical", 0), speed=stats.get("speed", 0),
                magic_power=stats.get("magic_power", 0), evasion=stats.get("evasion", 0),
                accuracy=stats.get("accuracy", 0), max_hp=stats.get("hp", 100),
            )
            if result.message_key == "low_mana":
                return "low_mana", run
            stage_state = apply_stage_mechanic(
                profile=stage_profile, turn=turn, action=action,
                player_hp=result.player_hp, player_mana=result.player_mana,
                enemy_hp=result.enemy_hp, damage=result.damage,
                spell_power=int(spell.get("power", 0)) if spell else 0,
            )
            player_hp = stage_state["player_hp"]
            mana = stage_state["player_mana"]
            stage_hp = stage_state["enemy_hp"]
            status = "lost" if player_hp <= 0 else "active"
            if stage_hp <= 0 and status == "active":
                if stage >= int(run["dungeon"]["stages"]):
                    boss_phase = True
                else:
                    stage += 1
                    stage_profile = build_stage_profile(run["dungeon"], stage)
                    stage_hp = stage_profile["enemy_hp"]

        revision = int(run.get("revision", 0))
        update = {
            "$set": {
                "stage": stage, "stage_hp": stage_hp, "stage_profile": (
                    build_stage_profile(run["dungeon"], stage) if stage != int(run["stage"])
                    else run.get("stage_profile", build_stage_profile(run["dungeon"], stage))
                ), "boss_hp": boss_hp,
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
                          "gold": int(run["dungeon"]["reward_gold"] * run.get("branch_reward_multiplier", 1.0))},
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


    async def choose_path(self, telegram_id: int, choice: str) -> tuple[str, dict | None]:
        """Persist a single branching decision for a labyrinth/puzzle dungeon."""
        run = await self.runs.find_one({"telegram_id": telegram_id, "status": "active"})
        if run is None:
            return "no_run", None
        node = run.get("branch_node")
        if not node:
            return "branch_unavailable", run
        outcome = choose_branch("ancient_vault", node, choice.strip().casefold())
        if outcome is None:
            return "branch_invalid", run
        history = list(run.get("branch_history", []))
        history.append({"node": node, "choice": choice.strip().casefold(),
                        "modifier": outcome["modifier"]})
        current_hp = int(run.get("player_hp", 100))
        current_mana = int(run.get("player_mana", 100))
        modifier = outcome["modifier"]
        hp_bonus = 14 if modifier == "ward" else (-8 if modifier == "attrition" else 0)
        mana_bonus = 18 if modifier == "cache" else 0
        reward_multiplier = 1.2 if modifier in {"cache", "risk"} else 1.0
        updated = await self.runs.find_one_and_update(
            {"_id": run["_id"], "revision": int(run.get("revision", 0)),
             "status": "active", "branch_node": node},
            {"$set": {"branch_node": outcome["node"], "branch_modifier": modifier,
                      "branch_history": history,
                      "player_hp": max(1, min(100, current_hp + hp_bonus)),
                      "player_mana": min(100, current_mana + mana_bonus),
                      "branch_reward_multiplier": reward_multiplier,
                      "updated_at": datetime.now(UTC)},
             "$inc": {"revision": 1}},
        )
        if updated is None:
            return "battle_conflict", None
        return "branch_chosen", await self.runs.find_one({"_id": run["_id"]})

    async def status(self, telegram_id: int) -> dict | None:
        return await self.runs.find_one({"telegram_id": telegram_id, "status": "active"})
