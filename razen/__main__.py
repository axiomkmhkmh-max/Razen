"""Application entry point."""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from pymongo import AsyncMongoClient

from razen.bot.handlers import register_text_handlers
from razen.config import get_settings
from razen.repositories.players import PlayerRepository
from razen.services.grimoires import GrimoireService
from razen.services.players import PlayerService


async def main() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    client = AsyncMongoClient(settings.mongodb_uri)
    database = client[settings.mongodb_database]
    players = PlayerRepository(database)
    await players.ensure_indexes()

    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher()
    register_text_handlers(dispatcher, PlayerService(players), GrimoireService(players))

    try:
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
