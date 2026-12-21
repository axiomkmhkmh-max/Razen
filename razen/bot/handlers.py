"""Telegram message handlers. Gameplay uses text messages, never keyboards."""

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from razen.interaction.router import TextRouter
from razen.locales import en, fa
from razen.services.players import PlayerService

router = Router()


def locale_for(language_code: str | None, default: str) -> str:
    code = (language_code or default).lower()
    return "fa" if code.startswith("fa") else "en"


def messages(locale: str) -> dict[str, str]:
    return fa.MESSAGES if locale == "fa" else en.MESSAGES


def build_text_router(players: PlayerService) -> TextRouter:
    text_router = TextRouter()

    async def show_help(message: Message, locale: str) -> None:
        await message.answer(messages(locale)["help"])

    async def show_profile(message: Message, locale: str) -> None:
        player = await players.get(message.from_user.id)
        if not player:
            await message.answer(messages(locale)["profile_missing"])
            return
        await message.answer(messages(locale)["profile"].format(
            name=player["name"], level=player["level"]
        ))

    async def begin(message: Message, locale: str) -> None:
        player = await players.get(message.from_user.id)
        if player:
            await message.answer(messages(locale)["profile"].format(
                name=player["name"], level=player["level"]
            ))
            return
        await players.begin_registration(message.from_user.id, locale)
        await message.answer(messages(locale)["registration_name"])

    text_router.register("help", {"راهنما", "help"}, show_help)
    text_router.register(
        "profile",
        {"دنیای من", "پروفایل من", "شخصیت من", "my world", "my profile"},
        show_profile,
    )
    text_router.register(
        "begin",
        {"شروع ماجراجویی", "شروع بازی", "begin adventure", "start adventure"},
        begin,
    )
    return text_router


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    locale = locale_for(message.from_user.language_code, "fa")
    await message.answer(messages(locale)["welcome"])


def register_text_handlers(dispatcher, players: PlayerService) -> None:
    text_router = build_text_router(players)

    @router.message()
    async def text_handler(message: Message) -> None:
        if not message.text or message.text.startswith("/"):
            return
        locale = locale_for(message.from_user.language_code, "fa")

        # A pending registration consumes the next plain-text message as the name.
        if await players.registration_pending(message.from_user.id):
            result = await players.register_name(message.from_user.id, message.text, locale)
            key = {
                "created": "registration_complete",
                "invalid": "name_invalid",
                "taken": "name_taken",
            }[result]
            await message.answer(messages(locale)[key])
            return

        route = text_router.resolve(message.text)
        if route is None:
            await message.answer(messages(locale)["unknown"])
            return
        await route.handler(message, locale)

    dispatcher.include_router(router)
