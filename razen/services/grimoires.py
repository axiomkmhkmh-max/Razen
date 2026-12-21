"""One-time grimoire ceremony service."""

from razen.domain.grimoire import roll_grimoire
from razen.repositories.players import PlayerRepository


class GrimoireService:
    def __init__(self, players: PlayerRepository):
        self.players = players

    async def award_once(self, telegram_id: int) -> tuple[str, dict | None]:
        player = await self.players.get_by_telegram_id(telegram_id)
        if player is None:
            return "no_character", None
        if player.get("grimoire") is not None:
            return "already_has_grimoire", player["grimoire"]

        award = roll_grimoire()
        document = {
            "rarity": award.rarity.key,
            "affinity": award.affinity_key,
            "power_factor": award.rarity.power_factor,
        }
        saved = await self.players.set_grimoire_if_empty(telegram_id, document)
        if saved:
            return "awarded", document

        # Another simultaneous request may have won the one-time award.
        latest = await self.players.get_by_telegram_id(telegram_id)
        if latest and latest.get("grimoire"):
            return "already_has_grimoire", latest["grimoire"]
        return "retry", None
