"""Application entry point."""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from pymongo import AsyncMongoClient

from razen.bot.handlers import register_text_handlers
from razen.config import get_settings
from razen.repositories.gameplay import GameplayRepository\nfrom razen.repositories.world_economy import WorldEconomyRepository
from razen.repositories.players import PlayerRepository
from razen.services.gameplay import GameplayService
from razen.services.grimoires import GrimoireService
from razen.services.players import PlayerService\nfrom razen.services.world_economy import WorldEconomyService


async def main() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    client = AsyncMongoClient(settings.mongodb_uri)
    database = client[settings.mongodb_database]
    players = PlayerRepository(database)
    gameplay_repository = GameplayRepository(database)
    await players.ensure_indexes()
    await gameplay_repository.ensure_indexes()\n    world_repository = WorldEconomyRepository(database)\n    await world_repository.ensure_indexes()

    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher()
    register_text_handlers(
        dispatcher, PlayerService(players), GrimoireService(players),
        GameplayService(gameplay_repository),\n        WorldEconomyService(world_repository, GameplayService(gameplay_repository)),
    )

    try:
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
