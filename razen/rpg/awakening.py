"""Passives, the domination bar and magical awakening (PvE)."""

import logging
import time

from aiogram import Bot
from aiogram.types import LabeledPrice
from pymongo import ASCENDING, AsyncMongoClient

from razen.config import get_settings
from razen.rpg import books, engine, ui
from razen.rpg.admin import Admin
from razen.rpg.extended import Extended, dispatcher_for, label

# tier: (extra damage %, damage refunded %, extra mana per turn, passive text)
PASSIVES = {
    "l": (0, 10, 0, "پوست جادویی: ۱۰٪ آسیب کمتر"),
    "m": (10, 0, 5, "فرمانروایی: ۱۰٪ آسیب بیشتر و مانای اضافه"),
    "x": (10, 10, 5, "دو پسیو: ۱۰٪ حمله و ۱۰٪ دفاع بیشتر، با مانای اضافه"),
}
TURNS = 3
COOLDOWN = 30 * 60


def empower(old: dict, new: dict, tier: str, max_hp: int) -> dict:
    """Apply passive and awakening bonuses to a turn that left both sides alive."""
    bonus, refund, mana, _ = PASSIVES.get(tier, (0, 0, 0, ""))
    awake = old.get("awake", 0)
    if awake:
        bonus, refund = bonus + 50, refund + 30
    b = dict(new)
    dealt = max(0, old["enemy_hp"] - new["enemy_hp"])
    taken = max(0, old["hp"] - new["hp"])
    # A bonus never finishes the fight; the next hit does, so rewards stay in one place.
    b["enemy_hp"] = max(1, new["enemy_hp"] - dealt * bonus // 100)
    b["hp"] = min(max_hp, new["hp"] + taken * refund // 100)
    b["mana"] = min(100, new["mana"] + mana)
    if awake:
        b["awake"] = awake - 1
    elif tier == "x":
        gain = (20 if dealt else 0) + (8 if taken else 0)
        b["dom"] = min(100, old.get("dom", 0) + gain)
    return b


class Awakening(Extended):
    async def screen(self, uid: int, data: str, text: str | None = None):
        if data.startswith(("aw:", "fin:")):
            return await self.power(uid, data)
        fighting = data.startswith(("act:", "ab:"))
        old = (await self.load(uid))["v2"].get("battle") if fighting else None
        result = await super().screen(uid, data, text)
        p = await self.load(uid)
        if p["v2"].get("reg"):
            return result
        battle = p["v2"].get("battle")
        if old and battle and (battle["id"], battle["turn"]) == (old["id"], old["turn"] + 1):
            tier = books.BOOKS[p["v2"]["book"]]["tier"]
            better = empower(old, battle, tier, engine.max_hp(p.get("level", 1)))
            await self.players.update_one(
                {"telegram_id": uid, "v2.battle.id": old["id"],
                 "v2.battle.turn": battle["turn"]}, {"$set": {"v2.battle": better}})
            # Keep the turn log that sits above the enemy card.
            log = result[0].split(f"\n{ui.LINE}\n", 1)[1].split("👹")[0].strip()
            p = await self.load(uid)
            result = self.decorate(p, ui.battle(p, log))
        if data == "me":
            passive = PASSIVES.get(books.BOOKS[p["v2"]["book"]]["tier"])
            if passive:
                return ui.card("👤 پروفایل", result[0].split(f"\n{ui.LINE}\n", 1)[1]
                               + f"\n\n✨ {passive[3]}", [("📚 کتابخانه", "bk")], ui.BACK)
        return self.awaken_buttons(p, result)

    def awaken_buttons(self, p: dict, screen):
        battle = p["v2"].get("battle")
        if (not battle or books.BOOKS[p["v2"]["book"]]["tier"] != "x"
                or not screen[0].startswith("⚔️ نبرد")):
            return screen
        rows = [[(b.text, b.callback_data) for b in row] for row in screen[1].inline_keyboard]
        tag = f"{battle['id']}:{battle['turn']}"
        if battle.get("awake"):
            status = f"🔥 بیداری فعاله: {battle['awake']} نوبت"
            if not battle.get("final_used"):
                rows.insert(0, [("☄️ قدرت نهایی", f"fin:{tag}")])
        else:
            wait = int(p["v2"].get("awake_ready", 0) - time.time())
            status = f"🔱 سلطه {ui.bar(battle.get('dom', 0), 100)}"
            if wait > 0:
                status += f"\n⏳ بیداری تا {wait // 60 + 1} دقیقه‌ی دیگه"
            elif battle.get("dom", 0) >= 100:
                rows.insert(0, [("🌟 بیداری جادویی", f"aw:{tag}")])
        body = screen[0].split(f"\n{ui.LINE}\n", 1)[1]
        return ui.card("⚔️ نبرد", f"{body}\n\n{status}", *rows)

    async def power(self, uid: int, data: str):
        home = await super().screen(uid, "resume")
        p = await self.load(uid)
        battle = p["v2"].get("battle")
        kind, battle_id, turn = data.split(":")
        if (not battle or p["v2"].get("reg") or not home[0].startswith("⚔️ نبرد")
                or (battle["id"], battle["turn"]) != (battle_id, int(turn))
                or books.BOOKS[p["v2"]["book"]]["tier"] != "x"):
            return self.awaken_buttons(p, home) if battle else home
        key = {"telegram_id": uid, "v2.battle.id": battle_id, "v2.battle.turn": int(turn)}
        change, note = None, ""
        ready = p["v2"].get("awake_ready", 0) <= time.time()
        if kind == "aw" and ready and battle.get("dom", 0) >= 100 and not battle.get("awake"):
            change = {"v2.battle.awake": TURNS, "v2.battle.dom": 0,
                      "v2.battle.final_used": False,
                      "v2.awake_ready": time.time() + COOLDOWN}
            note = f"🌟 {label(p['v2']['book'])} بیدار شد!"
        elif kind == "fin" and battle.get("awake") and not battle.get("final_used"):
            left = max(1, battle["enemy_hp"] - battle["enemy_max"] * 6 // 10)
            note = f"☄️ قدرت نهایی: {battle['enemy_hp'] - left} آسیب"
            change = {"v2.battle.enemy_hp": left, "v2.battle.final_used": True}
        if change:
            await self.players.update_one(key, {"$set": change})
            p = await self.load(uid)
        return self.awaken_buttons(p, self.decorate(p, ui.battle(p, note)))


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
    game = Awakening(database, admin, send, invoice)
    try:
        await database["players"].create_index([("telegram_id", ASCENDING)], unique=True)
        await database["players"].create_index([("name_normalized", ASCENDING)], unique=True)
        await dispatcher_for(game, bot).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
