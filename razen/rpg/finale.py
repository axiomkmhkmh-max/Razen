"""Runs the admission flow on top of the game, with photos and a live ceremony."""

import asyncio
import logging
import secrets

from aiogram import Bot, F
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, LabeledPrice, Message
from pymongo import ASCENDING, AsyncMongoClient
from pymongo.errors import DuplicateKeyError

from razen.config import get_settings
from razen.rpg import admission, ui, updates
from razen.rpg.admin import Admin
from razen.rpg.emoji import PremiumEmoji
from razen.rpg.extended import dispatcher_for
from razen.rpg.market import Market
from razen.rpg.world import SQUADS, hub

FRAMES = (
    "📚 ...\n\nهیچ اتفاقی نمی‌افته.",
    "📚 ▫️\n\nزمین زیر پات می‌لرزه...",
    "✨ 📕 ✨\n\nیه کتاب از بالاترین قفسه کنده شد!",
    "🌟🌟 📖 🌟🌟\n\nصفحه‌ها تندتند ورق می‌خورن...",
)


def birthplace() -> str:
    """Fate picks the kingdom, not the player."""
    return secrets.choice(list(ui.KINGDOMS))


class Finale(Market):
    def __init__(self, database, admin, send, invoice):
        super().__init__(database, admin, send, invoice)
        self.media = database["world_settings"]
        self.emoji = PremiumEmoji(database["world_settings"])

    async def load(self, uid: int) -> dict:
        """Everyone without a finished exam goes through the new admission."""
        p = await super().load(uid)
        v2 = p["v2"]
        reg = v2.get("reg")
        stale = reg is not None and reg.get("flow") != admission.FLOW
        missing = reg is None and not v2.get("exam_done") and "level" in p
        if stale or (missing and not v2.get("battle") and not v2.get("duel")):
            await self.players.update_one(
                {"telegram_id": uid},
                {"$set": {"v2.reg": admission.start("level" in p), "v2.seen": True}})
            p = await super().load(uid)
        return p

    async def screen(self, uid: int, data: str, text: str | None = None):
        p = await self.load(uid)
        reg = p["v2"].get("reg")
        is_admin = uid in self.admin.ids
        blocked = not is_admin and (
            p.get("moderation", {}).get("banned") or await self.admin.maintenance())
        command = bool(text) and text.startswith(("/paysupport", "/terms"))
        if not reg or blocked or command or (is_admin and data.startswith("adm:")):
            return await super().screen(uid, data, text)
        return await self.admit(p, data, text)

    async def save(self, p: dict, reg: dict) -> bool:
        """Store the next state only if nobody moved it first (double taps)."""
        done = await self.players.update_one(
            {"telegram_id": p["telegram_id"], "v2.reg.n": p["v2"]["reg"]["n"]},
            {"$set": {"v2.reg": reg}})
        return bool(done.modified_count)

    async def admit(self, p: dict, data: str, text: str | None):
        reg = p["v2"]["reg"]
        if reg["step"] in ("name", "rename"):
            if text is None or text.startswith("/"):
                return admission.render(reg)
            name = " ".join(text.split())
            if not 3 <= len(name) <= 20:
                return admission.render(reg, "اسم باید ۳ تا ۲۰ حرف باشه.")
            if await self.players.find_one({"name_normalized": name.casefold()}):
                return admission.render(reg, "این اسم گرفته شده.")
            new = reg | {"name": name, "n": reg["n"] + 1}
            if reg["step"] == "rename":
                new["step"] = "offers"
            else:
                new |= {"step": "q", "i": 0, "picks": [],
                        "region": reg.get("region") or birthplace()}
            await self.save(p, new)
            return admission.render(new)
        parts = data.split(":")
        if len(parts) != 4 or parts[0] != "reg" or parts[3] != str(reg["n"]):
            return admission.render(reg)
        _, action, value, _ = parts
        if reg["step"] == "tower" and action == "ok":
            return await self.grant(p)
        if reg["step"] == "offers" and action == "join":
            return await self.join(p, value)
        new = admission.advance(reg, action, value)
        note = ""
        if reg["step"] == "gate" and new["step"] == "name":
            new["region"] = birthplace()
            note = f"👁 چشماتو باز کردی...\nزادگاهت: پادشاهی {ui.KINGDOMS[new['region']]}"
        if new != reg and not await self.save(p, new):
            return admission.render((await self.load(p["telegram_id"]))["v2"]["reg"])
        return admission.render(new, note)

    async def grant(self, p: dict):
        """Hand out the grimoire. Returning players keep the one they use."""
        reg = p["v2"]["reg"]
        book = p["v2"].get("book") or admission.choose_book(reg["picks"])
        new = reg | {"step": "reveal", "book": book, "n": reg["n"] + 1}
        if not await self.save(p, new):
            return admission.render((await self.load(p["telegram_id"]))["v2"]["reg"])
        return admission.render(new)

    async def join(self, p: dict, squad: str):
        reg, uid = p["v2"]["reg"], p["telegram_id"]
        if squad not in admission.offers(reg["scores"]):
            return admission.render(reg)
        change = {"v2.reg": None, "v2.squad": squad, "v2.exam": reg["scores"],
                  "v2.exam_done": True, "combat_style": reg["style"]}
        if not reg.get("returning"):
            change |= {"name": reg["name"], "name_normalized": reg["name"].casefold(),
                       "region": reg["region"], "level": 1, "experience": 0, "gold": 100,
                       "v2.book": reg["book"], "v2.owned": [reg["book"]]}
        try:
            await self.players.update_one(
                {"telegram_id": uid, "v2.reg.n": reg["n"]}, {"$set": change})
        except DuplicateKeyError:
            new = reg | {"step": "rename", "n": reg["n"] + 1}
            await self.save(p, new)
            return admission.render(new, "این اسم همین الان گرفته شد.")
        note = f"🎉 به {SQUADS[squad][0]} خوش اومدی!"
        p = await self.load(uid)
        return self.with_story(p, hub(p, uid in self.admin.ids, note))

    async def page(self, p: dict, data: str, is_admin: bool):
        """Squads are earned in the exam, so the hub page no longer switches them."""
        if data.split(":")[1] == "squad":
            key = p["v2"].get("squad")
            title, about = SQUADS.get(key, ("بدون جوخه", ""))
            scores = p["v2"].get("exam", {})
            body = f"{title}\n{about}\n\nنمره‌ی آزمون: {sum(scores.values())}/100"
            return ui.card("🏰 جوخه‌ی من", body, [("‹ مقر اصلی", "home")])
        return await super().page(p, data, is_admin)

    async def photo(self, key: str) -> str | None:
        row = await self.media.find_one({"_id": "media"})
        return (row or {}).get(key)

    async def set_photo(self, uid: int, caption: str, file_id: str) -> str:
        parts = caption.split()
        if uid not in self.admin.ids or len(parts) != 2 or parts[1] not in admission.STAGE_PHOTOS:
            return "فقط ادمین. کپشن: /photo نام\n" + " ".join(admission.STAGE_PHOTOS)
        await self.media.update_one(
            {"_id": "media"}, {"$set": {parts[1]: file_id}}, upsert=True)
        return f"✅ عکس مرحله‌ی {parts[1]} ذخیره شد."


def finale_dispatcher(game: Finale, bot):
    dispatcher = dispatcher_for(game, bot)

    async def admission_button(callback: CallbackQuery) -> None:
        await callback.answer()
        message = callback.message
        if not isinstance(message, Message) or message.chat.type != "private":
            return
        uid = callback.from_user.id
        before = (await game.load(uid))["v2"].get("reg")
        text, keys = await game.screen(uid, callback.data)
        after = (await game.load(uid))["v2"].get("reg")
        try:
            if before and after and before["step"] == "tower" and after["step"] == "reveal":
                for frame in FRAMES:
                    await message.edit_text(frame)
                    await asyncio.sleep(1.3)
            key = admission.photo_key(after) if after else None
            changed = key and (not before or admission.photo_key(before) != key)
            picture = await game.photo(key) if changed else None
            if picture:
                await message.edit_reply_markup(reply_markup=None)
                await message.answer_photo(picture)
                await message.answer(text, reply_markup=keys)
            else:
                await message.edit_text(text, reply_markup=keys)
        except TelegramBadRequest as error:
            if "not modified" not in str(error):
                raise

    async def begin(message: Message) -> None:
        uid = message.from_user.id
        text, keys = await game.screen(uid, "home", message.text)
        reg = (await game.load(uid))["v2"].get("reg")
        picture = await game.photo(admission.photo_key(reg)) if reg else None
        if picture:
            await message.answer_photo(picture)
        await message.answer(text, reply_markup=keys)

    async def upload(message: Message) -> None:
        await message.answer(await game.set_photo(
            message.from_user.id, message.caption, message.photo[-1].file_id))

    async def teach_emoji(message: Message) -> None:
        if message.from_user.id not in game.admin.ids:
            await message.answer("فقط ادمین.")
            return
        await message.answer(await game.emoji.command(message.text, message.entities))

    # Each one is moved ahead of the catch-all handlers registered earlier.
    dispatcher.callback_query.register(admission_button, F.data.startswith("reg:"))
    handlers = dispatcher.callback_query.handlers
    handlers.insert(0, handlers.pop())
    for handler, filters in (
            (begin, (F.chat.type == "private", F.text.startswith("/start"))),
            (teach_emoji, (F.chat.type == "private", F.text.startswith("/emoji"))),
            (upload, (F.chat.type == "private", F.photo, F.caption.startswith("/photo")))):
        dispatcher.message.register(handler, *filters)
        handlers = dispatcher.message.handlers
        handlers.insert(0, handlers.pop())
    updates.attach(dispatcher, game)
    return dispatcher


async def run() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())
    bot = Bot(token=settings.bot_token)
    client = AsyncMongoClient(settings.mongodb_uri)
    database = client[settings.mongodb_database]

    async def send(uid, text, keys):
        await bot.send_message(uid, text, reply_markup=keys)

    async def invoice(uid, title, payload, price):
        await bot.send_invoice(
            chat_id=uid, title=title, description="خرید دائمی در RAZEN", payload=payload,
            provider_token="", currency="XTR", prices=[LabeledPrice(label=title, amount=price)])

    admin = Admin(database, set(settings.admin_id_set) | {int(settings.owner_id)},
                  bot.send_message)
    game = Finale(database, admin, send, invoice)
    try:
        await database["players"].create_index([("telegram_id", ASCENDING)], unique=True)
        await database["players"].create_index([("name_normalized", ASCENDING)], unique=True)
        await database["listings"].create_index([("state", ASCENDING), ("at", ASCENDING)])
        await game.emoji.load()
        bot.session.middleware(game.emoji)
        await finale_dispatcher(game, bot).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
