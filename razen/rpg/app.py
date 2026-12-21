"""Telegram layer: one message that acts as the game screen."""

import logging

from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from pymongo import ASCENDING, AsyncMongoClient

from razen.config import get_settings
from razen.rpg import engine


def kb(*rows: list[tuple[str, str]]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=text, callback_data=data) for text, data in row]
        for row in rows
    ])


def bar(value: int, maximum: int) -> str:
    filled = -(-value * 10 // maximum)
    return "▰" * filled + "▱" * (10 - filled)


BACK = [("🏠 خانه", "home")]


def home_screen(p: dict) -> tuple[str, InlineKeyboardMarkup]:
    level = p.get("level", 1)
    icon, element = engine.ELEMENTS[p["v2"]["element"]]
    text = (
        f"{icon} {p.get('name', 'جادوگر')} | جادوی {element}\n"
        f"⭐ سطح {level}  ({p.get('experience', 0)}/{engine.xp_needed(level)})\n"
        f"💰 {p.get('gold', 0)} سکه  |  🧪 {p['v2'].get('potions', 0)} معجون"
    )
    fight = ("⚔️ ادامه‌ی نبرد", "resume") if p["v2"].get("battle") else ("🗺 ماجراجویی", "map")
    return text, kb([fight], [("🧪 مغازه", "shop"), ("🏆 برترین‌ها", "top")])


def battle_screen(p: dict, log: str = "") -> tuple[str, InlineKeyboardMarkup]:
    b = p["v2"]["battle"]
    level = p.get("level", 1)
    text = (
        f"{log}\n\n" if log else ""
    ) + (
        f"👹 {b['enemy']} (سطح {b['foe_level']})\n"
        f"{bar(b['enemy_hp'], b['enemy_max'])} {b['enemy_hp']}\n\n"
        f"🧙 تو\n❤️ {bar(b['hp'], engine.max_hp(level))} {b['hp']}\n"
        f"🔷 مانا {b['mana']}\n\n{engine.INTENTS[b['intent']]}"
    )
    tag = f"{b['id']}:{b['turn']}"
    icon = engine.ELEMENTS[p["v2"]["element"]][0]
    return text, kb(
        [("🗡 حمله", f"act:attack:{tag}"), (f"{icon} طلسم", f"act:spell:{tag}")],
        [("🛡 دفاع", f"act:guard:{tag}"),
         (f"🧪 معجون ({p['v2'].get('potions', 0)})", f"act:potion:{tag}")],
        [("🏃 فرار", f"act:flee:{tag}")],
    )


class Game:
    def __init__(self, database):
        self.players = database["players"]

    async def load(self, user) -> dict:
        """Fetch or create a player. Old accounts keep level, gold and name."""
        p = await self.players.find_one({"telegram_id": user.id})
        if p is None:
            await self.players.update_one(
                {"telegram_id": user.id},
                {"$setOnInsert": {
                    "telegram_id": user.id, "name": user.first_name[:24],
                    "name_normalized": f"tg:{user.id}",
                    "level": 1, "experience": 0, "gold": 100,
                }},
                upsert=True,
            )
            p = await self.players.find_one({"telegram_id": user.id})
        if "v2" not in p:
            v2 = {"element": engine.element_for(p.get("grimoire")), "potions": 2, "battle": None}
            await self.players.update_one(
                {"telegram_id": user.id, "v2": {"$exists": False}}, {"$set": {"v2": v2}})
            p = await self.players.find_one({"telegram_id": user.id})
        return p

    async def screen(self, user, data: str) -> tuple[str, InlineKeyboardMarkup]:
        p = await self.load(user)
        uid = {"telegram_id": user.id}
        level = p.get("level", 1)
        battle = p["v2"].get("battle")

        if data.startswith("act:"):
            _, action, battle_id, turn = data.split(":")
            if not battle or (battle["id"], battle["turn"]) != (battle_id, int(turn)):
                return battle_screen(p) if battle else home_screen(p)
            if action == "potion" and p["v2"].get("potions", 0) < 1:
                return battle_screen(p, "معجون نداری.")
            new, log, status = engine.play(battle, action, level)
            if status == "refused":
                return battle_screen(p, log)
            change = {"$set": {"v2.battle": new if status == "fight" else None}}
            if status == "won":
                new_level, xp, got_xp, gold = engine.reward(
                    level, p.get("experience", 0), new["foe_level"])
                change["$set"] |= {"level": new_level, "experience": xp}
                change["$inc"] = {"gold": gold}
                log += f"\n\n🎉 بردی! +{got_xp} تجربه، +{gold} سکه"
                if new_level > level:
                    log += f"\n⭐ رسیدی به سطح {new_level}!"
            if action == "potion":
                change.setdefault("$inc", {})["v2.potions"] = -1
            # The filter makes a double tap count only once.
            result = await self.players.update_one(
                uid | {"v2.battle.id": battle_id, "v2.battle.turn": int(turn)}, change)
            p = await self.load(user)
            if not result.modified_count:
                return home_screen(p)
            if status == "fight":
                return battle_screen(p, log)
            if status == "lost":
                log += "\n\n💀 شکست خوردی. دوباره امتحان کن."
            text, keys = home_screen(p)
            return f"{log}\n\n{text}", keys

        if battle and data in ("resume", "map") or battle and data.startswith("go:"):
            return battle_screen(p)
        if data == "map":
            rows = [
                [(name if level >= need else f"🔒 {name} (سطح {need})", f"go:{key}")]
                for key, (name, need, _) in engine.REGIONS.items()
            ]
            return "کجا بریم؟", kb(*rows, BACK)
        if data.startswith("go:"):
            key = data[3:]
            if key not in engine.REGIONS or level < engine.REGIONS[key][1]:
                return "هنوز برای اونجا آماده نیستی.", kb([("🗺 نقشه", "map")], BACK)
            await self.players.update_one(
                uid | {"v2.battle": None},
                {"$set": {"v2.battle": engine.new_battle(key, level)}})
            return battle_screen(await self.load(user))
        if data in ("shop", "buy"):
            note = ""
            if data == "buy":
                result = await self.players.update_one(
                    uid | {"gold": {"$gte": engine.POTION_PRICE},
                           "v2.potions": {"$lt": engine.MAX_POTIONS}},
                    {"$inc": {"gold": -engine.POTION_PRICE, "v2.potions": 1}})
                note = "✅ خریدی.\n" if result.modified_count else "سکه کم داری یا کیفت پره.\n"
                p = await self.load(user)
            text = f"{note}🧪 معجون جان: {engine.POTION_PRICE} سکه\n💰 {p.get('gold', 0)}"
            return text + f"  |  🧪 {p['v2']['potions']}", kb([("خرید معجون", "buy")], BACK)
        if data == "top":
            cursor = self.players.find().sort(
                [("level", -1), ("experience", -1)]).limit(10)
            lines = [f"{i}. {r.get('name', 'جادوگر')} | سطح {r.get('level', 1)}"
                     for i, r in enumerate(await cursor.to_list(10), 1)]
            return "🏆 برترین‌ها\n" + "\n".join(lines), kb(BACK)
        return home_screen(p)


def build_dispatcher(game: Game) -> Dispatcher:
    dispatcher = Dispatcher()

    @dispatcher.message(F.chat.type == "private")
    async def on_message(message: Message) -> None:
        text, keys = await game.screen(message.from_user, "home")
        await message.answer(text, reply_markup=keys)

    @dispatcher.callback_query()
    async def on_button(callback: CallbackQuery) -> None:
        await callback.answer()
        if not isinstance(callback.message, Message) or callback.message.chat.type != "private":
            return
        text, keys = await game.screen(callback.from_user, callback.data or "home")
        try:
            await callback.message.edit_text(text, reply_markup=keys)
        except TelegramBadRequest as error:
            if "not modified" not in str(error):
                raise

    return dispatcher


async def run() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())
    bot = Bot(token=settings.bot_token)
    client = AsyncMongoClient(settings.mongodb_uri)
    players = client[settings.mongodb_database]["players"]
    try:
        await players.create_index([("telegram_id", ASCENDING)], unique=True)
        await build_dispatcher(Game(client[settings.mongodb_database])).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
