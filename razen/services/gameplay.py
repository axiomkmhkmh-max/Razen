"""Application services for progression, combat, shared world and squads."""

import re

from razen.data.endgame import EQUIPMENT
from razen.data.enemies import ENEMIES
from razen.data.spells import SPELLS
from razen.domain.combat import resolve_turn
from razen.domain.operations import equipment_bonuses, equipped_item_effects
from razen.repositories.gameplay import GameplayRepository

REGIONS = {
    "central": ("قلمرو مرکزی", "Central Kingdom"),
    "forest": ("جنگل زمرد", "Emerald Forest"),
    "ruins": ("ویرانه‌های باستانی", "Ancient Ruins"),
}


class GameplayService:
    def __init__(self, repository: GameplayRepository, operations=None):
        self.repo = repository
        self.operations = operations

    async def train(self, telegram_id: int) -> tuple[dict | None, int]:
        if await self.repo.players.find_one({"telegram_id": telegram_id}, {"_id": 1}) is None:
            return None, 25
        if self.operations is not None and not await self.operations.claim_action(telegram_id, "train"):
            return None, -1
        player = await self.repo.add_experience(telegram_id, 25)
        return player, 25

    async def spellbook(self, telegram_id: int) -> tuple[dict | None, list[tuple[str, dict]]]:
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        if not player:
            return None, []
        affinity = (player.get("grimoire") or {}).get("affinity")
        level = int(player.get("level", 1))
        spells = [(key, spell) for key, spell in SPELLS.items()
                  if spell["affinity"] == affinity and spell["level"] <= level]
        return player, spells

    async def start_battle(self, telegram_id: int) -> tuple[bool, dict | None]:
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        if not player:
            return False, None
        existing = await self.repo.get_battle(telegram_id)
        if existing:
            return False, existing
        level = int(player.get("level", 1))
        enemy_key = "ancient_guardian" if level >= 8 else "forest_beast" if level >= 4 else "rogue_mage"
        enemy = ENEMIES[enemy_key]
        locale = player.get("locale", "fa")
        stats = dict(player.get("stats", {}))
        for stat, bonus in equipment_bonuses(player.get("equipment", {}), EQUIPMENT).items():
            stats[stat] = stats.get(stat, 0) + bonus
        battle = {
            "enemy": enemy_key,
            "enemy_name": enemy["fa"] if locale == "fa" else enemy["en"],
            "enemy_attack": enemy["attack"],
            "enemy_style": enemy.get("style", "balanced"),
            "enemy_xp": enemy["xp"],
            "enemy_gold": enemy["gold"],
            "enemy_hp": enemy["hp"] + max(0, level - enemy["min_level"]) * 14,
            "player_hp": stats.get("hp", 100),
            "player_mana": stats.get("mana", 100),
            "turn": 0,
            "enemy_status": None,
            "enemy_status_turns": 0,
        }
        if not await self.repo.create_battle(telegram_id, battle):
            return False, await self.repo.get_battle(telegram_id)
        return True, battle

    async def battle_action(
        self, telegram_id: int, action: str, spell_key: str | None = None
    ) -> tuple[str, dict | None]:
        battle = await self.repo.get_battle(telegram_id)
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        if not battle or not player:
            return "no_battle", None
        spell = SPELLS.get(spell_key) if spell_key else None
        if action == "spell" and (
            spell is None
            or spell["affinity"] != (player.get("grimoire") or {}).get("affinity")
            or spell["level"] > player.get("level", 1)
        ):
            return "unknown_spell", battle
        stats = dict(player.get("stats", {}))
        for stat, bonus in equipment_bonuses(player.get("equipment", {}), EQUIPMENT).items():
            stats[stat] = stats.get(stat, 0) + bonus
        result = resolve_turn(
            action=action,
            player_hp=battle["player_hp"],
            player_mana=battle["player_mana"],
            enemy_hp=battle["enemy_hp"],
            strength=stats.get("strength", 10),
            defense=stats.get("defense", 10),
            spell=spell,
            enemy_attack=battle.get("enemy_attack", 12),
            enemy_status=battle.get("enemy_status"),
            enemy_status_turns=battle.get("enemy_status_turns", 0),
            enemy_style=battle.get("enemy_style", "balanced"),
            turn_number=int(battle.get("turn", 0)) + 1,
            gear_effects=equipped_item_effects(player.get("equipment", {}), EQUIPMENT),
            critical=stats.get("critical", 0), speed=stats.get("speed", 0),
            magic_power=stats.get("magic_power", 0), evasion=stats.get("evasion", 0),
            accuracy=stats.get("accuracy", 0), max_hp=stats.get("hp", 100),
        )
        battle.update({
            "player_hp": result.player_hp,
            "player_mana": result.player_mana,
            "enemy_hp": result.enemy_hp,
            "turn": battle.get("turn", 0) + 1,
            "enemy_status": result.enemy_status,
            "enemy_status_turns": result.enemy_status_turns,
        })
        revision = int(battle.get("revision", 0))
        if result.player_hp <= 0:
            if not await self.repo.finish_battle(telegram_id, revision):
                return "battle_conflict", None
            return "defeat", battle
        if result.enemy_hp <= 0:
            if not await self.repo.finish_battle(telegram_id, revision):
                return "battle_conflict", None
            await self.repo.add_experience(telegram_id, int(battle.get("enemy_xp", 45)))
            await self.repo.players.update_one(
                {"telegram_id": telegram_id, "gold": {"$exists": False}},
                {"$set": {"gold": 100}},
            )
            await self.repo.players.update_one(
                {"telegram_id": telegram_id},
                {"$inc": {"gold": int(battle.get("enemy_gold", 12))}},
            )
            return "victory", battle
        if not await self.repo.compare_and_save_battle(telegram_id, revision, battle):
            return "battle_conflict", None
        return result.message_key, battle

    async def explore(self, telegram_id: int, region: str) -> tuple[str, dict]:
        if region not in REGIONS:
            region = "central"
        existing = await self.repo.players.find_one({"telegram_id": telegram_id})
        if existing is None:
            return region, {"player": None, "world": await self.repo.world_state()}
        await self.repo.explore(telegram_id, region)
        player = await self.repo.add_experience(telegram_id, 10)
        state = await self.repo.world_state()
        return region, {"player": player, "world": state}

    async def create_squad(self, telegram_id: int, name: str) -> bool:
        clean = name.strip()
        if not 2 <= len(clean) <= 24 or not re.fullmatch(r"[\w\- آ-ی]+", clean):
            return False
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        if player is None or player.get("squad"):
            return False
        return await self.repo.create_squad(telegram_id, clean, clean.casefold())

    async def join_squad(self, telegram_id: int, name: str) -> bool:
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        if player is None or player.get("squad"):
            return False
        return await self.repo.join_squad(telegram_id, name.strip().casefold())

    async def squad(self, telegram_id: int) -> dict | None:
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        if not player or not player.get("squad"):
            return None
        return await self.repo.get_squad(player["squad"])
