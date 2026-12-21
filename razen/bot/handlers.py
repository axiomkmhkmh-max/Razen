"""Telegram message handlers. Gameplay uses text messages, never keyboards."""

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from razen.interaction.router import TextRouter
from razen.locales import en, fa
from razen.services.grimoires import GrimoireService
from razen.services.players import PlayerService

router = Router()


def locale_for(language_code: str | None, default: str) -> str:
    code = (language_code or default).lower()
    return "fa" if code.startswith("fa") else "en"


def messages(locale: str) -> dict[str, str]:
    return fa.MESSAGES if locale == "fa" else en.MESSAGES


def build_text_router(players: PlayerService, grimoires: GrimoireService) -> TextRouter:
    text_router = TextRouter()

    async def show_help(message: Message, locale: str) -> None:
        await message.answer(messages(locale)["help"])

    async def show_profile(message: Message, locale: str) -> None:
        player = await players.get(message.from_user.id)
        if not player:
            await message.answer(messages(locale)["profile_missing"])
            return
        grimoire = player.get("grimoire")
        rarity = grimoire.get("rarity", "unknown") if grimoire else "none"
        affinity = grimoire.get("affinity", "unknown") if grimoire else "none"
        await message.answer(messages(locale)["profile"].format(
            name=player["name"], level=player["level"],
            grimoire=rarity, affinity=affinity,
        ))

    async def begin(message: Message, locale: str) -> None:
        player = await players.get(message.from_user.id)
        if player:
            await show_profile(message, locale)
            return
        await players.begin_registration(message.from_user.id, locale)
        await message.answer(messages(locale)["registration_name"])

    async def grimoire_ceremony(message: Message, locale: str) -> None:
        status, award = await grimoires.award_once(message.from_user.id)
        key = {
            "no_character": "profile_missing",
            "already_has_grimoire": "grimoire_existing",
            "awarded": "grimoire_awarded",
            "retry": "grimoire_retry",
        }[status]
        if status == "awarded" and award:
            await message.answer(messages(locale)[key].format(
                rarity=award["rarity"], affinity=award["affinity"]
            ))
        else:
            await message.answer(messages(locale)[key])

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
    text_router.register(
        "grimoire_ceremony",
        {"مراسم گریمور", "دریافت گریمور", "گریمور من", "grimoire ceremony", "my grimoire"},
        grimoire_ceremony,
    )
    return text_router


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    locale = locale_for(message.from_user.language_code, "fa")
    await message.answer(messages(locale)["welcome"])


def register_text_handlers(dispatcher, players: PlayerService, grimoires: GrimoireService) -> None:
    text_router = build_text_router(players, grimoires)

    @router.message()
    async def text_handler(message: Message) -> None:
        if not message.text or message.text.startswith("/"):
            return
        locale = locale_for(message.from_user.language_code, "fa")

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
