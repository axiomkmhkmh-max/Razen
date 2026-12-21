"""Application services for the first five connected gameplay systems."""

import re

from razen.data.spells import SPELLS\nfrom razen.data.enemies import ENEMIES
from razen.domain.combat import resolve_turn
from razen.repositories.gameplay import GameplayRepository


REGIONS = {
    "central": ("قلمرو مرکزی", "Central Kingdom"),
    "forest": ("جنگل زمرد", "Emerald Forest"),
    "ruins": ("ویرانه‌های باستانی", "Ancient Ruins"),
}


class GameplayService:
    def __init__(self, repository: GameplayRepository):
        self.repo = repository

    async def train(self, telegram_id: int) -> tuple[dict | None, int]:
        player = await self.repo.add_experience(telegram_id, 25)
        return player, 25

    async def spellbook(self, telegram_id: int) -> tuple[dict | None, list[tuple[str, dict]]]:
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        if not player:
            return None, []
        affinity = (player.get("grimoire") or {}).get("affinity")
        level = int(player.get("level", 1))
        spells = [
            (key, spell)
            for key, spell in SPELLS.items()
            if spell["affinity"] == affinity and spell["level"] <= level
        ]
        return player, spells

    async def start_battle(self, telegram_id: int) -> tuple[bool, dict | None]:
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        if not player:
            return False, None
        existing = await self.repo.get_battle(telegram_id)
        if existing:
            return False, existing
        stats = player.get("stats", {})
        battle = {
            "enemy": "rogue_mage",
            "enemy_hp": 90 + player.get("level", 1) * 8,
            "player_hp": stats.get("hp", 100),
            "player_mana": stats.get("mana", 100),
            "turn": 0,
        }
        await self.repo.save_battle(telegram_id, battle)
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
        stats = player.get("stats", {})
        result = resolve_turn(
            action=action,
            player_hp=battle["player_hp"],
            player_mana=battle["player_mana"],
            enemy_hp=battle["enemy_hp"],
            strength=stats.get("strength", 10),
            defense=stats.get("defense", 10),
            spell=spell,
        )
        battle.update({
            "player_hp": result.player_hp,
            "player_mana": result.player_mana,
            "enemy_hp": result.enemy_hp,
            "turn": battle.get("turn", 0) + 1,\n            "enemy_status": result.enemy_status,\n            "enemy_status_turns": result.enemy_status_turns,
        })
        if result.player_hp <= 0:
            await self.repo.save_battle(telegram_id, None)
            return "defeat", battle
        if result.enemy_hp <= 0:
            await self.repo.save_battle(telegram_id, None)
            await self.repo.add_experience(telegram_id, int(battle.get("enemy_xp", 45)))
            return "victory", battle
        await self.repo.save_battle(telegram_id, battle)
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
