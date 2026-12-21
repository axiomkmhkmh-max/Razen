"""Telegram message handlers. Gameplay uses text messages, never keyboards."""

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from razen.data.spells import SPELLS
from razen.interaction.router import TextRouter
from razen.locales import en, fa
from razen.services.gameplay import GameplayService
from razen.services.grimoires import GrimoireService
from razen.services.players import PlayerService

router = Router()


def locale_for(language_code: str | None, default: str) -> str:
    code = (language_code or default).lower()
    return "fa" if code.startswith("fa") else "en"


def messages(locale: str) -> dict[str, str]:
    return fa.MESSAGES if locale == "fa" else en.MESSAGES


def build_text_router(players: PlayerService, grimoires: GrimoireService,
                      game: GameplayService) -> TextRouter:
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
            xp=player.get("experience", 0),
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
        key = {"no_character": "profile_missing", "already_has_grimoire": "grimoire_existing",
               "awarded": "grimoire_awarded", "retry": "grimoire_retry"}[status]
        if status == "awarded" and award:
            await message.answer(messages(locale)[key].format(
                rarity=award["rarity"], affinity=award["affinity"]))
        else:
            await message.answer(messages(locale)[key])

    async def train(message: Message, locale: str) -> None:
        player, gained = await game.train(message.from_user.id)
        if player is None:
            await message.answer(messages(locale)["profile_missing"])
            return
        await message.answer(messages(locale)["trained"].format(
            gained=gained, level=player["level"], xp=player["experience"]))

    async def spellbook(message: Message, locale: str) -> None:
        player, spells = await game.spellbook(message.from_user.id)
        if player is None:
            await message.answer(messages(locale)["profile_missing"])
            return
        if not spells:
            await message.answer(messages(locale)["spellbook_empty"])
            return
        lines = [messages(locale)["spellbook_title"]]
        for key, spell in spells:
            title = spell["fa"] if locale == "fa" else spell["en"]
            lines.append(f"• {title} — {key} | MP {spell['mana']}")
        await message.answer("\n".join(lines))

    async def start_battle(message: Message, locale: str) -> None:
        started, battle = await game.start_battle(message.from_user.id)
        if battle is None:
            await message.answer(messages(locale)["profile_missing"])
        elif started:
            await message.answer(messages(locale)["battle_started"].format(
                hp=battle["player_hp"], enemy_hp=battle["enemy_hp"]))
        else:
            await message.answer(messages(locale)["battle_exists"].format(
                hp=battle["enemy_hp"]))

    async def battle_action(message: Message, locale: str, action: str,
                            spell_key: str | None = None) -> None:
        status, battle = await game.battle_action(message.from_user.id, action, spell_key)
        if status == "no_battle":
            await message.answer(messages(locale)["no_battle"])
            return
        if status == "unknown_spell":
            await message.answer(messages(locale)["unknown_spell"])
            return
        await message.answer(messages(locale)[f"battle_{status}"].format(
            hp=battle["player_hp"], enemy_hp=battle["enemy_hp"],
            mana=battle["player_mana"]))

    async def explore(message: Message, locale: str, region: str) -> None:
        key, result = await game.explore(message.from_user.id, region)
        if result["player"] is None:
            await message.answer(messages(locale)["profile_missing"])
            return
        title = dict((k, v[0 if locale == "fa" else 1]) for k, v in game_regions().items())[key]
        await message.answer(messages(locale)["explored"].format(
            region=title, total=result["world"].get("explorations", 0),
            level=result["player"]["level"]))

    async def squad_status(message: Message, locale: str) -> None:
        squad = await game.squad(message.from_user.id)
        if not squad:
            await message.answer(messages(locale)["no_squad"])
            return
        await message.answer(messages(locale)["squad_info"].format(
            name=squad["name"], members=len(squad["members"]),
            reputation=squad.get("reputation", 0)))

    text_router.register("help", {"راهنما", "help"}, show_help)
    text_router.register("profile", {"دنیای من", "پروفایل من", "شخصیت من", "my world", "my profile"}, show_profile)
    text_router.register("begin", {"شروع ماجراجویی", "شروع بازی", "begin adventure", "start adventure"}, begin)
    text_router.register("grimoire_ceremony", {"مراسم گریمور", "دریافت گریمور", "گریمور من", "grimoire ceremony", "my grimoire"}, grimoire_ceremony)
    text_router.register("train", {"تمرین جادو", "تمرین", "train magic"}, train)
    text_router.register("spellbook", {"دفتر جادو", "جادوهای من", "spellbook"}, spellbook)
    text_router.register("battle_start", {"شروع نبرد", "مبارزه", "start battle"}, start_battle)
    text_router.register("battle_strike", {"ضربه", "حمله", "strike"}, lambda m, l: battle_action(m, l, "strike"))
    text_router.register("battle_guard", {"دفاع", "دفاع کن", "guard"}, lambda m, l: battle_action(m, l, "guard"))
    text_router.register("explore", {"اکتشاف", "گشت‌وگذار", "explore"}, lambda m, l: explore(m, l, "central"))
    text_router.register("forest", {"جنگل زمرد", "emerald forest"}, lambda m, l: explore(m, l, "forest"))
    text_router.register("ruins", {"ویرانه‌های باستانی", "ancient ruins"}, lambda m, l: explore(m, l, "ruins"))
    text_router.register("squad", {"جوخه من", "گروه من", "my squad"}, squad_status)
    return text_router


def game_regions():
    from razen.services.gameplay import REGIONS
    return REGIONS


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    locale = locale_for(message.from_user.language_code, "fa")
    await message.answer(messages(locale)["welcome"])


def register_text_handlers(dispatcher, players: PlayerService, grimoires: GrimoireService,
                           game: GameplayService) -> None:
    text_router = build_text_router(players, grimoires, game)

    @router.message()
    async def text_handler(message: Message) -> None:
        if not message.text or message.text.startswith("/"):
            return
        locale = locale_for(message.from_user.language_code, "fa")
        if await players.registration_pending(message.from_user.id):
            result = await players.register_name(message.from_user.id, message.text, locale)
            key = {"created": "registration_complete", "invalid": "name_invalid",
                   "taken": "name_taken"}[result]
            await message.answer(messages(locale)[key])
            return

        phrase = message.text.strip()
        if phrase.startswith("جادو ") or phrase.casefold().startswith("cast "):
            raw_spell = phrase[5:].strip()
            spell_key = raw_spell.casefold().replace(" ", "_")
            status, battle = await game.battle_action(message.from_user.id, "spell", spell_key)
            if status == "no_battle":
                await message.answer(messages(locale)["no_battle"])
            elif status == "unknown_spell":
                await message.answer(messages(locale)["unknown_spell"])
            else:
                await message.answer(messages(locale)[f"battle_{status}"].format(
                    hp=battle["player_hp"], enemy_hp=battle["enemy_hp"],
                    mana=battle["player_mana"]))
            return
        create_prefix = "ساخت جوخه " if locale == "fa" else "create squad "
        join_prefix = "عضویت جوخه " if locale == "fa" else "join squad "
        if phrase.casefold().startswith(create_prefix.casefold()):
            created = await game.create_squad(message.from_user.id, phrase[len(create_prefix):])
            await message.answer(messages(locale)["squad_created"] if created else messages(locale)["squad_failed"])
            return
        if phrase.casefold().startswith(join_prefix.casefold()):
            joined = await game.join_squad(message.from_user.id, phrase[len(join_prefix):])
            await message.answer(messages(locale)["squad_joined"] if joined else messages(locale)["squad_failed"])
            return

        route = text_router.resolve(phrase)
        if route is None:
            await message.answer(messages(locale)["unknown"])
            return
        await route.handler(message, locale)

    dispatcher.include_router(router)
