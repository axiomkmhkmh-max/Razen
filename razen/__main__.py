"""Application entry point."""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from pymongo import AsyncMongoClient

from razen.bot.handlers import locale_for, register_text_handlers
from razen.bot.panels import setup_panels
from razen.config import get_settings
from razen.repositories.gameplay import GameplayRepository
from razen.repositories.operations import OperationsRepository
from razen.repositories.players import PlayerRepository
from razen.repositories.world_economy import WorldEconomyRepository
from razen.services.boss_fights import BossFightService
from razen.services.coop_dungeons import CoopDungeonService
from razen.services.coop_raids import CoopRaidService
from razen.services.dungeon_runs import DungeonRunService
from razen.services.gameplay import GameplayService
from razen.services.grimoires import GrimoireService
from razen.services.minigames import MiniGameService
from razen.services.operations import OperationsService
from razen.services.players import PlayerService
from razen.services.world_economy import WorldEconomyService


async def main() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    bot = Bot(token=settings.bot_token)
    client = AsyncMongoClient(settings.mongodb_uri)
    database = client[settings.mongodb_database]
    players = PlayerRepository(database)
    gameplay_repository = GameplayRepository(database)
    world_repository = WorldEconomyRepository(database)
    operations_repository = OperationsRepository(database)
    await players.ensure_indexes()
    await gameplay_repository.ensure_indexes()
    await world_repository.ensure_indexes()
    await operations_repository.ensure_indexes()
    mini_games = MiniGameService(database)
    await mini_games.ensure_indexes()
    boss_fights = BossFightService(database)
    await boss_fights.ensure_indexes()
    dungeon_runs = DungeonRunService(database)
    await dungeon_runs.ensure_indexes()
    coop_raids = CoopRaidService(database)
    await coop_raids.ensure_indexes()
    coop_dungeons = CoopDungeonService(database)
    await coop_dungeons.ensure_indexes()

    operations = OperationsService(
        operations_repository, settings.admin_id_set,
        bot=bot, log_channel_id=settings.log_channel_id_value, owner_id=settings.owner_id,
    )
    gameplay = GameplayService(gameplay_repository, operations)
    world = WorldEconomyService(world_repository, gameplay, operations)
    player_service = PlayerService(players)
    dispatcher = Dispatcher()
    register_text_handlers(
        dispatcher, player_service, GrimoireService(players), gameplay,
        world, operations, mini_games, boss_fights, dungeon_runs, coop_raids, coop_dungeons
    )
    setup_panels(dispatcher, bot, player_service, locale_for)

    try:
        await client.admin.command("ping")
        identity = await bot.get_me()
        logging.getLogger(__name__).info(
            "RAZEN startup checks passed: mongo=ok telegram_bot_id=%s version=%s",
            identity.id, settings.app_version,
        )
        release_result = await operations.announce_release(settings.app_version)
        logging.getLogger(__name__).info("RAZEN release announcement: %s", release_result)
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
