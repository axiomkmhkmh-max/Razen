"""Bag, player market, squads and squad raids, using the old game's collections."""

import logging
import random
import secrets
import time
from datetime import UTC, datetime

from aiogram import Bot
from aiogram.types import LabeledPrice
from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ASCENDING, AsyncMongoClient
from pymongo.errors import DuplicateKeyError

from razen.config import get_settings
from razen.data.content_catalog import MATERIALS, item_by_id
from razen.rpg import engine, ui
from razen.rpg.admin import Admin
from razen.rpg.awakening import Awakening
from razen.rpg.extended import dispatcher_for

MATERIAL_NAMES = dict(zip(MATERIALS, (
    "کریستال مانا", "گیاه زنده", "تکه‌ی باستانی", "سنگ اخگر", "ابریشم یخی",
    "هسته‌ی طوفان", "غبار خلأ", "تکه‌ی خورشید", "سنگ ماه", "نخ روح"), strict=True))
SQUAD_SIZE = 5
RAID_WAIT = 10 * 60


def item_name(key: str) -> str:
    item = item_by_id(key)
    return MATERIAL_NAMES.get(key) or (item["name_fa"] if item else key)


def object_id(value: str):
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


class Social(Awakening):
    def __init__(self, database, admin, send, invoice):
        super().__init__(database, admin, send, invoice)
        self.bag = database["player_inventory"]
        self.market = database["market_listings"]
        self.squads = database["squads"]

    async def give(self, uid: int, item: str, amount: int = 1) -> None:
        await self.bag.update_one(
            {"telegram_id": uid}, {"$inc": {f"items.{item}": amount}}, upsert=True)

    async def screen(self, uid: int, data: str, text: str | None = None):
        p = await self.load(uid)
        blocked = uid not in self.admin.ids and (
            p.get("moderation", {}).get("banned") or await self.admin.maintenance())
        if blocked or p["v2"].get("reg"):
            return await super().screen(uid, data, text)
        ask = p["v2"].get("ask")
        if ask:
            await self.players.update_one({"telegram_id": uid}, {"$set": {"v2.ask": None}})
            if text and not text.startswith("/"):
                return await self.answer(p, ask, text.strip())
        if data.startswith("iv"):
            return await self.inventory(p, data)
        if data.startswith("mk"):
            return await self.shop_floor(p, data)
        if data.startswith("sq"):
            return await self.squad(p, data)
        fighting = data.startswith(("act:", "ab:"))
        result = await super().screen(uid, data, text)
        if fighting:
            after = await self.load(uid)
            if after.get("gold", 0) > p.get("gold", 0) and not after["v2"].get("battle"):
                drop = secrets.choice(MATERIALS)
                await self.give(uid, drop)
                body = result[0].split(f"\n{ui.LINE}\n", 1)[1]
                rows = [[(b.text, b.callback_data) for b in r] for r in result[1].inline_keyboard]
                return ui.card("🎁 غنیمت", f"{item_name(drop)}\n\n{body}", *rows)
        buttons = [b.callback_data for r in result[1].inline_keyboard for b in r]
        if "me" in buttons and "shop" in buttons:
            rows = [[(b.text, b.callback_data) for b in r] for r in result[1].inline_keyboard]
            rows.insert(2, [("🎒 کیف", "iv"), ("🏪 بازار", "mk"), ("🛡 جوخه", "sq")])
            title, body = result[0].split(f"\n{ui.LINE}\n", 1)
            return ui.card(title, body, *rows)
        return result

    async def inventory(self, p: dict, data: str):
        uid = p["telegram_id"]
        doc = await self.bag.find_one({"telegram_id": uid}) or {}
        items = {k: v for k, v in doc.get("items", {}).items() if v > 0}
        _, _, key = data.partition(":")
        if data.startswith("iv:") and key in items:
            await self.players.update_one(
                {"telegram_id": uid}, {"$set": {"v2.ask": {"kind": "price", "item": key}}})
            return ui.card("🏪 فروش", f"قیمت «{item_name(key)}» رو به سکه بفرست.", ui.BACK)
        rows = [[(f"{item_name(k)} ×{v}", f"iv:{k}")] for k, v in list(items.items())[:30]]
        body = "برای فروش، روی آیتم بزن." if items else "کیفت خالیه. با بردن نبرد پر می‌شه."
        return ui.card("🎒 کیف", body, *rows, ui.BACK)

    async def answer(self, p: dict, ask: dict, text: str):
        uid = p["telegram_id"]
        if ask["kind"] == "price":
            if not text.isdecimal() or not 1 <= int(text) <= 1_000_000:
                return ui.card("🏪 فروش", "قیمت باید عددی بین ۱ تا ۱۰۰۰۰۰۰ باشه.",
                               [("🎒 کیف", "iv")])
            item = ask["item"]
            taken = await self.bag.update_one(
                {"telegram_id": uid, f"items.{item}": {"$gte": 1}},
                {"$inc": {f"items.{item}": -1}})
            if not taken.modified_count:
                return ui.card("🏪 فروش", "این آیتم رو نداری.", ui.BACK)
            await self.market.insert_one({
                "seller_id": uid, "item": item, "quantity": 1, "price": int(text),
                "status": "active", "created_at": datetime.now(UTC)})
            return ui.card("✅ آگهی ثبت شد", f"{item_name(item)} • {int(text)} سکه",
                           [("🏪 بازار", "mk")], ui.BACK)
        name = " ".join(text.split())
        if not 3 <= len(name) <= 20 or p.get("squad"):
            return ui.card("🛡 جوخه", "اسم باید ۳ تا ۲۰ حرف باشه و عضو جوخه‌ای نباشی.",
                           [("🛡 جوخه", "sq")])
        try:
            await self.squads.insert_one({
                "name": name, "name_normalized": name.casefold(), "leader_id": uid,
                "members": [uid], "reputation": 0, "level": 1})
        except DuplicateKeyError:
            return ui.card("🛡 جوخه", "این اسم گرفته شده.", [("🛡 جوخه", "sq")])
        await self.players.update_one(
            {"telegram_id": uid}, {"$set": {"squad": name.casefold()}})
        return await self.squad(await self.load(uid), "sq")

    async def shop_floor(self, p: dict, data: str):
        uid = p["telegram_id"]
        parts = data.split(":")
        note = ""
        listing_id = object_id(parts[2]) if len(parts) == 3 else None
        if listing_id:
            row = await self.market.find_one({"_id": listing_id, "status": "active"})
            mine = row is not None and row["seller_id"] == uid
            if row is None:
                note = "این آگهی دیگه فعال نیست."
            elif parts[1] == "cancel" and mine:
                done = await self.market.update_one(
                    {"_id": listing_id, "status": "active"}, {"$set": {"status": "cancelled"}})
                if done.modified_count:
                    await self.give(uid, row["item"], row["quantity"])
                    note = "آگهی لغو شد و آیتم برگشت."
            elif parts[1] == "buy" and not mine:
                # Claim the listing first so two buyers can never both get it.
                claim = await self.market.update_one(
                    {"_id": listing_id, "status": "active"},
                    {"$set": {"status": "sold", "buyer_id": uid}})
                if claim.modified_count:
                    paid = await self.players.update_one(
                        {"telegram_id": uid, "gold": {"$gte": row["price"]}},
                        {"$inc": {"gold": -row["price"]}})
                    if paid.modified_count:
                        await self.players.update_one(
                            {"telegram_id": row["seller_id"]},
                            {"$inc": {"gold": row["price"]}})
                        await self.give(uid, row["item"], row["quantity"])
                        note = "✅ خریدی."
                    else:
                        await self.market.update_one(
                            {"_id": listing_id}, {"$set": {"status": "active"}})
                        note = "سکه‌ات کافی نیست."
                p = await self.load(uid)
        cursor = self.market.find({"status": "active"}).sort("created_at", -1).limit(10)
        rows = []
        for row in await cursor.to_list(10):
            action, mark = (("cancel", "✖️ لغو") if row["seller_id"] == uid
                            else ("buy", f"{row['price']}💰"))
            rows.append([(f"{item_name(row['item'])} ×{row['quantity']} • {mark}",
                          f"mk:{action}:{row['_id']}")])
        body = f"{note}\n💰 {p.get('gold', 0)}\n" + ("آگهی‌های تازه:" if rows else "بازار خالیه.")
        return ui.card("🏪 بازار", body.strip(), *rows, [("🎒 فروش از کیف", "iv")], ui.BACK)

    async def squad(self, p: dict, data: str):
        uid = p["telegram_id"]
        me = {"telegram_id": uid}
        squad = None
        if p.get("squad"):
            squad = await self.squads.find_one({"name_normalized": p["squad"]})
        if squad is None:
            if data == "sq:new":
                await self.players.update_one(me, {"$set": {"v2.ask": {"kind": "squad"}}})
                return ui.card("🛡 جوخه‌ی جدید", "اسم جوخه رو بفرست.", ui.BACK)
            target = object_id(data[8:]) if data.startswith("sq:join:") else None
            if target:
                # members.4 exists only when all five seats are taken.
                joined = await self.squads.update_one(
                    {"_id": target, f"members.{SQUAD_SIZE - 1}": {"$exists": False}},
                    {"$addToSet": {"members": uid}})
                row = await self.squads.find_one({"_id": target})
                if joined.modified_count and row:
                    await self.players.update_one(me, {"$set": {"squad": row["name_normalized"]}})
                    return await self.squad(await self.load(uid), "sq")
            cursor = self.squads.find({}).sort("reputation", -1).limit(20)
            rows = [[(f"{s['name']} ({len(s['members'])}/{SQUAD_SIZE})", f"sq:join:{s['_id']}")]
                    for s in await cursor.to_list(20) if len(s["members"]) < SQUAD_SIZE]
            return ui.card("🛡 جوخه", "به یه جوخه ملحق شو یا خودت بساز.",
                           *rows, [("➕ ساخت جوخه", "sq:new")], ui.BACK)

        key = {"_id": squad["_id"]}
        note = ""
        if data == "sq:leave":
            await self.players.update_one(me, {"$set": {"squad": None}})
            left = [m for m in squad["members"] if m != uid]
            if not left:
                await self.squads.delete_one(key)
            else:
                leader = left[0] if squad["leader_id"] == uid else squad["leader_id"]
                await self.squads.update_one(
                    key, {"$set": {"members": left, "leader_id": leader}})
            return ui.card("🛡 جوخه", "از جوخه خارج شدی.", [("🛡 جوخه‌ها", "sq")], ui.BACK)
        if data == "sq:raid":
            note = await self.raid(p, squad)
        squad = await self.squads.find_one(key)
        raid = squad.get("raid")
        body = (f"{note}\n\n" if note else "") + (
            f"{squad['name']}\n👥 {len(squad['members'])}/{SQUAD_SIZE}"
            f"   🏅 {squad.get('reputation', 0)}")
        if raid:
            body += f"\n\n🐉 باس رید\n{ui.bar(raid['hp'], raid['max'])} {raid['hp']}"
        button = "⚔️ ضربه به باس" if raid else "🐉 شروع رید"
        return ui.card("🛡 جوخه", body, [(button, "sq:raid")],
                       [("🔄 تازه‌سازی", "sq"), ("🚪 خروج", "sq:leave")], ui.BACK)

    async def raid(self, p: dict, squad: dict) -> str:
        uid, key = p["telegram_id"], {"_id": squad["_id"]}
        raid = squad.get("raid")
        if not raid:
            today = int(time.time() // 86400)
            hp = 400 * len(squad["members"]) + 40 * p.get("level", 1)
            started = await self.squads.update_one(
                key | {"raid": None, "raid_day": {"$ne": today}},
                {"$set": {"raid_day": today, "raid": {
                    "n": 0, "hp": hp, "max": hp, "hits": {}, "last": {}}}})
            return "🐉 رید شروع شد!" if started.modified_count else "رید امروز انجام شده."
        now = time.time()
        wait = RAID_WAIT - (now - raid["last"].get(str(uid), 0))
        if wait > 0:
            return f"⏳ ضربه‌ی بعدی تا {int(wait // 60) + 1} دقیقه‌ی دیگه."
        damage = 40 + p.get("level", 1) * 6 + random.randint(0, 20)
        new = {
            "n": raid["n"] + 1, "max": raid["max"], "hp": max(0, raid["hp"] - damage),
            "hits": raid["hits"] | {str(uid): raid["hits"].get(str(uid), 0) + damage},
            "last": raid["last"] | {str(uid): now},
        }
        hit = await self.squads.update_one(
            key | {"raid.n": raid["n"]}, {"$set": {"raid": new if new["hp"] else None}})
        if not hit.modified_count:
            return "هم‌تیمی‌ات همزمان ضربه زد، دوباره بزن."
        if new["hp"]:
            return f"⚔️ {damage} آسیب!"
        for member in new["hits"]:
            await self.reward_raider(int(member))
        await self.squads.update_one(key, {"$inc": {"reputation": 10}})
        return "🏆 باس شکست خورد! هر کی ضربه زده ۱۵۰ سکه، XP و یه غنیمت گرفت."

    async def reward_raider(self, uid: int) -> None:
        for _ in range(5):
            p = await self.players.find_one({"telegram_id": uid})
            if p is None:
                return
            level, xp = p.get("level", 1), p.get("experience", 0)
            new_level, new_xp, _, _ = engine.reward(level, xp, level)
            done = await self.players.update_one(
                {"telegram_id": uid, "level": level, "experience": xp},
                {"$set": {"level": new_level, "experience": new_xp}, "$inc": {"gold": 150}})
            if done.modified_count:
                await self.give(uid, secrets.choice(MATERIALS))
                return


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
            chat_id=uid, title=title, description="گریمور دائمی در RAZEN", payload=payload,
            provider_token="", currency="XTR", prices=[LabeledPrice(label=title, amount=price)])

    admin = Admin(database, set(settings.admin_id_set) | {int(settings.owner_id)},
                  bot.send_message)
    game = Social(database, admin, send, invoice)
    try:
        await database["players"].create_index([("telegram_id", ASCENDING)], unique=True)
        await database["players"].create_index([("name_normalized", ASCENDING)], unique=True)
        await database["squads"].create_index([("name_normalized", ASCENDING)], unique=True)
        await database["player_inventory"].create_index([("telegram_id", ASCENDING)], unique=True)
        await dispatcher_for(game, bot).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
