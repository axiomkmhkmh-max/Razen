"""The slash command menu and the \"bot was updated\" notice."""

import asyncio
import logging
import os

from aiogram import Bot, F
from aiogram.exceptions import TelegramAPIError, TelegramRetryAfter
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    BotCommand,
    BotCommandScopeChat,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonCommands,
    Message,
)
from pymongo.errors import DuplicateKeyError

# command -> (screen it opens, menu description). /start has its own handler.
MENU = {
    "start": ("home", "🍀 شروع / مقر اصلی"),
    "me": ("hub:me", "🧙 جادوگر من"),
    "map": ("map", "🗺 ماجراجویی"),
    "duel": ("duel", "⚔️ دوئل"),
    "squad": ("hub:squad", "🏰 جوخه"),
    "book": ("hub:book", "📚 برج گریمور"),
    "shop": ("shop", "🧪 مغازه"),
    "daily": ("hub:daily", "🎁 پاداش روزانه"),
    "top": ("top", "🏆 برترین‌ها"),
    "help": ("help", "❔ راهنما"),
}
# Handled elsewhere in the game, only listed here.
PAYMENT = {"paysupport": "💳 پشتیبانی پرداخت", "terms": "📜 قوانین"}
NOTICE = "🔄 RAZEN آپدیت شد!\n\nبرای دیدن تغییرات، ربات رو یه دور از نو شروع کن."


def commands() -> list[BotCommand]:
    listed = {name: about for name, (_, about) in MENU.items()} | PAYMENT
    return [BotCommand(command=name, description=about) for name, about in listed.items()]


async def claim(settings, version: str) -> bool:
    """True only once per version, so a plain restart stays silent."""
    try:
        done = await settings.update_one(
            {"_id": "release", "version": {"$ne": version}},
            {"$set": {"version": version}}, upsert=True)
    except DuplicateKeyError:
        return False
    return bool(done.modified_count or done.upserted_id)


async def announce(bot: Bot, players) -> None:
    keys = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="🔄 شروع دوباره", callback_data="home")]])
    sent = 0
    async for row in players.find({}, {"telegram_id": 1}):
        for _ in range(2):
            try:
                await bot.send_message(row["telegram_id"], NOTICE, reply_markup=keys)
                sent += 1
            except TelegramRetryAfter as error:
                await asyncio.sleep(error.retry_after)
                continue
            except TelegramAPIError:
                pass  # blocked the bot or deleted the account
            break
        await asyncio.sleep(0.05)  # stay under Telegram's broadcast limit
    logging.info("Update notice sent to %s players", sent)


def attach(dispatcher, game) -> None:
    tasks = set()

    async def open_screen(message: Message, command: CommandObject) -> None:
        data = MENU[command.command][0]
        text, keys = await game.screen(message.from_user.id, data, message.text)
        await message.answer(text, reply_markup=keys)

    async def on_startup(bot: Bot) -> None:
        await bot.set_my_commands(commands())
        await bot.set_chat_menu_button(menu_button=MenuButtonCommands())
        extra = [BotCommand(command="emoji", description="✨ ایموجی پرمیوم")]
        for uid in game.admin.ids:
            try:
                await bot.set_my_commands(
                    commands() + extra, scope=BotCommandScopeChat(chat_id=uid))
            except TelegramAPIError:
                pass  # this admin never opened the bot
        version = os.getenv("APP_VERSION") or os.getenv("RAILWAY_GIT_COMMIT_SHA")
        # game.media is the world_settings collection.
        if version and await claim(game.media, version):
            task = asyncio.create_task(announce(bot, game.players))
            tasks.add(task)
            task.add_done_callback(tasks.discard)

    # /start keeps its own handler, which also shows the stage photo.
    dispatcher.message.register(
        open_screen, F.chat.type == "private", Command(*(set(MENU) - {"start"})))
    handlers = dispatcher.message.handlers
    handlers.insert(0, handlers.pop())
    dispatcher.startup.register(on_startup)
