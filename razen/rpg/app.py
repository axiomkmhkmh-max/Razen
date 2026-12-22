"""Telegram layer: routes messages and buttons to panels."""

import logging
import time

from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, Message
from pymongo import ASCENDING, AsyncMongoClient

from razen.config import get_settings
from razen.rpg import engine, signup, ui
from razen.rpg.admin import PLAYERS, Admin, stamp

HELP = ("دشمن قبل از هر حرکت قصدش رو نشون می‌ده.\n"
        "⚠️ ضربه‌ی سنگین: دفاع کن.\nگارد باز: محکم‌ترین ضربه‌ات رو بزن.")


class Game:
    def __init__(self, database, admin: Admin):
        self.players = database["players"]
        self.admin = admin

    async def load(self, uid: int) -> dict:
        """Old accounts keep their progress. New ones start registration."""
        await self.admin.refresh()
        key = {"telegram_id": uid}
        p = await self.players.find_one(key)
        if p is None:
            await self.players.update_one(key, {"$setOnInsert": key | {
                "name_normalized": f"tg:{uid}"}}, upsert=True)
            p = await self.players.find_one(key)
        if "v2" not in p:
            v2 = {"element": engine.element_for(p.get("grimoire")), "potions": 2,
                  "battle": None, "reg": None if "level" in p else {"step": "name"}}
            await self.players.update_one(key | {"v2": {"$exists": False}}, {"$set": {"v2": v2}})
            p = await self.players.find_one(key)
        now, change = time.time(), {}
        mod = p.get("moderation", {})
        if mod.get("banned") and mod.get("until") and mod["until"] <= now:
            change["moderation.banned"] = False
        if now - p["v2"].get("last_seen", 0) > 600:
            change["v2.last_seen"] = now
        if change:
            await self.players.update_one(key, {"$set": change})
            p = await self.players.find_one(key)
        return p

    async def screen(self, uid: int, data: str, text: str | None = None):
        p = await self.load(uid)
        is_admin = uid in self.admin.ids
        if not is_admin:
            mod = p.get("moderation", {})
            if mod.get("banned"):
                body = "حسابت مسدود شده."
                if mod.get("reason"):
                    body += f"\nدلیل: {mod['reason']}"
                if mod.get("until"):
                    body += f"\nتا: {stamp(mod['until'])}"
                return ui.card("⛔ دسترسی بسته", body)
            if await self.admin.maintenance():
                return ui.card("🛠 تعمیرات", "بازی موقتاً بسته‌ست. کمی بعد برگرد.")

        if p["v2"].get("reg"):
            done = await signup.handle(self.players, p, data, text)
            if done:
                return done
            p = await self.load(uid)
            icon, name = ui.element(p)
            return ui.home(p, is_admin, f"📖 گریمورت باز شد: جادوی {name} {icon}")

        if is_admin and text is not None and p["v2"].get("wait"):
            if not text.startswith("/"):
                return await self.admin.text(p, text)
            await self.admin.wait(uid, None)
        if data.startswith("adm:"):
            return await self.admin.button(p, data) if is_admin else ui.home(p, False)
        if is_admin and data == "home" and p["v2"].get("wait"):
            await self.admin.wait(uid, None)

        key = {"telegram_id": uid}
        level = p.get("level", 1)
        battle = p["v2"].get("battle")
        if data.startswith("act:"):
            return await self.act(p, data, is_admin)
        if battle and (data in ("resume", "map") or data.startswith("go:")):
            return ui.battle(p)
        if data == "map":
            rows = [[(name if level >= need else f"🔒 {name} (سطح {need})", f"go:{region}")]
                    for region, (name, need, _) in engine.REGIONS.items()]
            return ui.card("🗺 نقشه", "کجا بریم؟", *rows, ui.BACK)
        if data.startswith("go:"):
            region = data[3:]
            if region not in engine.REGIONS or level < engine.REGIONS[region][1]:
                return ui.card("🔒 قفل", "هنوز برای اونجا آماده نیستی.", ui.BACK)
            await self.players.update_one(
                key | {"v2.battle": None},
                {"$set": {"v2.battle": engine.new_battle(region, level)}})
            return ui.battle(await self.load(uid))
        if data in ("shop", "buy"):
            note = ""
            if data == "buy":
                result = await self.players.update_one(
                    key | {"gold": {"$gte": engine.POTION_PRICE},
                           "v2.potions": {"$lt": engine.MAX_POTIONS}},
                    {"$inc": {"gold": -engine.POTION_PRICE, "v2.potions": 1}})
                note = "✅ خریدی.\n" if result.modified_count else "سکه کم داری یا کیفت پره.\n"
                p = await self.load(uid)
            body = (f"{note}معجون جان: {engine.POTION_PRICE} سکه\n"
                    f"💰 {p.get('gold', 0)}   🧪 {p['v2']['potions']}")
            return ui.card("🧪 مغازه", body, [("خرید معجون", "buy")], ui.BACK)
        if data == "me":
            return ui.profile(p)
        if data == "help":
            return ui.card("❔ راهنما", HELP, ui.BACK)
        if data == "top":
            cursor = self.players.find(PLAYERS).sort(
                [("level", -1), ("experience", -1)]).limit(10)
            rows = [f"{i}. {r.get('name', 'جادوگر')} • سطح {r['level']}"
                    for i, r in enumerate(await cursor.to_list(10), 1)]
            return ui.card("🏆 برترین‌ها", "\n".join(rows), ui.BACK)
        return ui.home(p, is_admin)

    async def act(self, p: dict, data: str, is_admin: bool):
        uid = p["telegram_id"]
        level = p.get("level", 1)
        battle = p["v2"].get("battle")
        _, action, battle_id, turn = data.split(":")
        if not battle or (battle["id"], battle["turn"]) != (battle_id, int(turn)):
            return ui.battle(p) if battle else ui.home(p, is_admin)
        if action == "potion" and p["v2"].get("potions", 0) < 1:
            return ui.battle(p, "معجون نداری.")
        new, log, status = signup.play_styled(battle, action, level, p.get("combat_style"))
        if status == "refused":
            return ui.battle(p, log)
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
            {"telegram_id": uid, "v2.battle.id": battle_id, "v2.battle.turn": int(turn)}, change)
        p = await self.load(uid)
        if result.modified_count and status == "fight":
            return ui.battle(p, log)
        if status == "lost":
            log += "\n\n💀 شکست خوردی. دوباره امتحان کن."
        return ui.home(p, is_admin, log if result.modified_count else "")


def build_dispatcher(game: Game) -> Dispatcher:
    dispatcher = Dispatcher()

    @dispatcher.message(F.chat.type == "private", F.text)
    async def on_message(message: Message) -> None:
        text, keys = await game.screen(message.from_user.id, "home", message.text)
        await message.answer(text, reply_markup=keys)

    @dispatcher.callback_query()
    async def on_button(callback: CallbackQuery) -> None:
        await callback.answer()
        if not isinstance(callback.message, Message) or callback.message.chat.type != "private":
            return
        text, keys = await game.screen(callback.from_user.id, callback.data or "home")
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
    database = client[settings.mongodb_database]
    admin = Admin(database, set(settings.admin_id_set) | {int(settings.owner_id)},
                  bot.send_message)
    try:
        await database["players"].create_index([("telegram_id", ASCENDING)], unique=True)
        await database["players"].create_index([("name_normalized", ASCENDING)], unique=True)
        await build_dispatcher(Game(database, admin)).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
