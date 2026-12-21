"""Player registration and profile application service."""

import re
import unicodedata

from razen.interaction.router import normalize_phrase
from razen.repositories.players import PlayerRepository


def normalize_name(name: str) -> str:
    return normalize_phrase(name)


class PlayerService:
    def __init__(self, players: PlayerRepository):
        self.players = players

    async def get(self, telegram_id: int) -> dict | None:
        return await self.players.get_by_telegram_id(telegram_id)

    async def create(self, telegram_id: int, name: str, locale: str) -> str:
        clean_name = unicodedata.normalize("NFKC", name).strip()
        if not 2 <= len(clean_name) <= 24 or not re.fullmatch(r"[\w\- آ-ی]+", clean_name, re.UNICODE):
            return "invalid"
        normalized = normalize_name(clean_name)
        created = await self.players.create(telegram_id, clean_name, normalized, locale)
        return "created" if created else "taken"
