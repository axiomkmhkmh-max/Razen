"""Grimoire abilities, profile, Telegram Stars shop and duels on top of the base game."""

import logging
import secrets
import time

from aiogram import Bot, F
from aiogram.types import LabeledPrice, Message, PreCheckoutQuery
from pymongo import ASCENDING, AsyncMongoClient
from pymongo.errors import DuplicateKeyError

from razen.config import get_settings
from razen.rpg import books, engine, ui
from razen.rpg.admin import Admin
from razen.rpg.app import Game, build_dispatcher

TERMS = ("کتاب‌های متیک و افسانه‌ای با Telegram Stars فروخته می‌شن و دائمی‌ان. "
         "قدرت‌ها همچنان با مستری باز می‌شن. برای مشکل پرداخت: /paysupport")
DUEL_TIMEOUT = 300


def label(key: str) -> str:
    book = books.BOOKS[key]
    return f"{book['icon']} {book['name']}"


class Extended(Game):
    def __init__(self, database, admin, send, invoice):
        super().__init__(database, admin)
        self.duels = database["duels"]
        self.payments = database["payments"]
        self.send = send
        self.invoice = invoice

    async def load(self, uid: int) -> dict:
        p = await super().load(uid)
        if not p["v2"].get("reg") and "book" not in p["v2"]:
            book = books.starter(p.get("grimoire"))
            await self.players.update_one(
                {"telegram_id": uid, "v2.book": {"$exists": False}},
                {"$set": {"v2.book": book, "v2.owned": [book]}})
            p = await super().load(uid)
        return p

    def wins(self, p: dict) -> int:
        return p["v2"].get("mastery", {}).get(p["v2"]["book"], 0)

    async def screen(self, uid: int, data: str, text: str | None = None):
        p = await self.load(uid)
        blocked = uid not in self.admin.ids and (
            p.get("moderation", {}).get("banned") or await self.admin.maintenance())
        if text and text.startswith("/paysupport"):
            return ui.card("💳 پشتیبانی پرداخت",
                           f"آیدیت ({uid}) و رسید Stars رو برای مدیر بازی بفرست.", ui.BACK)
        if text and text.startswith("/terms"):
            return ui.card("📜 قوانین خرید", TERMS, ui.BACK)
        if blocked or p["v2"].get("reg"):
            result = await super().screen(uid, data, text)
            p = await self.load(uid)
            if blocked or p["v2"].get("reg"):
                return result
            return self.decorate(p, ui.home(
                p, uid in self.admin.ids, f"📖 گریمورت: {label(p['v2']['book'])}"))
        if data == "me":
            return self.profile(p)
        if data.startswith("bk"):
            return await self.library(p, data)
        if data.startswith("d"):
            return await self.duel(p, data)
        if data.startswith("ab:"):
            return self.decorate(p, await self.ability(p, data))
        result = await super().screen(uid, data, text)
        if data.startswith("act:"):
            after = await self.load(uid)
            if after.get("gold", 0) > p.get("gold", 0):
                await self.gain_mastery(p)
        return self.decorate(await self.load(uid), result)

    async def gain_mastery(self, p: dict) -> None:
        await self.players.update_one(
            {"telegram_id": p["telegram_id"]},
            {"$inc": {f"v2.mastery.{p['v2']['book']}": 1}})

    def decorate(self, p: dict, screen):
        """Swap the generic spell for grimoire abilities and add the new menu items."""
        text, keys = screen
        book = p["v2"]["book"]
        text = text.replace(ui.element(p)[0], books.BOOKS[book]["icon"])
        datas = [b.callback_data for row in keys.inline_keyboard for b in row]
        rows = [[(b.text, b.callback_data) for b in row] for row in keys.inline_keyboard]
        battle = p["v2"].get("battle")
        if battle and any(d.startswith("act:") for d in datas):
            tag = f"{battle['id']}:{battle['turn']}"
            rows[0] = [r for r in rows[0] if not r[1].startswith("act:spell")]
            rows[1:1] = [
                [(f"{books.BOOKS[book]['skills'][s][0]} ({books.COSTS[s]})", f"ab:{s}:{tag}")]
                for s in books.unlocked(book, self.wins(p))]
        elif "me" in datas:
            rows.insert(2, [("⚔️ دوئل", "duel"), ("📚 کتابخانه", "bk")])
        body = text.split(f"\n{ui.LINE}\n", 1)
        return ui.card(body[0], body[1], *rows)

    def profile(self, p: dict):
        level, book, wins = p.get("level", 1), p["v2"]["book"], self.wins(p)
        xp, need = p.get("experience", 0), engine.xp_needed(level)
        lines = []
        for slot, (name, _) in enumerate(books.BOOKS[book]["skills"]):
            goal = books.needed(book, slot)
            mark = "✅" if wins >= goal else f"🔒 {wins}/{goal}"
            lines.append(f"{'💠' if slot == 4 else '▫️'} {name}  {mark}")
        duels = p["v2"].get("duels", {})
        body = (
            f"{p.get('name', 'جادوگر')}  •  {ui.KINGDOMS.get(p.get('region'), '—')}\n\n"
            f"⭐ لول {level}\n{ui.bar(xp, need)}  XP {xp}/{need}\n"
            f"❤️ {engine.max_hp(level)}   🗡 حمله {14 + level * 3}\n"
            f"💰 {p.get('gold', 0)}   ⚔️ برد {duels.get('win', 0)} / باخت {duels.get('loss', 0)}\n\n"
            f"{label(book)}\n{books.TIERS[books.BOOKS[book]['tier']][0]}  •  مستری {wins}\n"
            + "\n".join(lines))
        return ui.card("👤 پروفایل", body, [("📚 کتابخانه", "bk")], ui.BACK)

    async def library(self, p: dict, data: str):
        uid = p["telegram_id"]
        owned = p["v2"]["owned"]
        _, _, arg = data.partition(":")
        key = {"telegram_id": uid}
        if data.startswith("bkuse:") and arg in owned:
            if p["v2"].get("battle") or p["v2"].get("duel"):
                return ui.card("📚 کتابخانه", "وسط نبرد نمی‌شه کتاب عوض کرد.", ui.BACK)
            await self.players.update_one(key, {"$set": {"v2.book": arg}})
            return self.profile(await self.load(uid))
        if data.startswith("bkbuy:") and arg in books.BOOKS:
            price = books.TIERS[books.BOOKS[arg]["tier"]][4]
            if price and arg not in owned:
                await self.invoice(uid, label(arg), f"g:{arg}", price)
                return ui.card("⭐ خرید", "فاکتور Stars برات فرستاده شد.\n" + TERMS, ui.BACK)
        if data.startswith("bkv:") and arg in books.BOOKS:
            book = books.BOOKS[arg]
            tier = books.TIERS[book["tier"]]
            body = tier[0] + "\n" + "\n".join(
                f"▫️ {name}  •  {books.needed(arg, s)} برد"
                for s, (name, _) in enumerate(book["skills"]))
            button = ([("✅ انتخاب", f"bkuse:{arg}")] if arg in owned
                      else [(f"⭐ خرید با {tier[4]} استارز", f"bkbuy:{arg}")])
            return ui.card(label(arg), body, button, [("‹ کتابخانه", "bk")])
        rows = [[(f"✅ {label(k)}", f"bkv:{k}")] for k in owned]
        rows += [[(f"⭐{books.TIERS[b['tier']][4]} {label(k)}", f"bkv:{k}")]
                 for k, b in books.BOOKS.items()
                 if books.TIERS[b["tier"]][4] and k not in owned]
        return ui.card("📚 کتابخانه", "کتاب‌های تو و کتاب‌های ویژه", *rows, ui.BACK)

    async def ability(self, p: dict, data: str):
        uid, level = p["telegram_id"], p.get("level", 1)
        battle = p["v2"].get("battle")
        _, slot, battle_id, turn = data.split(":")
        slot, book = int(slot), p["v2"]["book"]
        if not battle or (battle["id"], battle["turn"]) != (battle_id, int(turn)):
            return ui.battle(p) if battle else ui.home(p, uid in self.admin.ids)
        if slot not in books.unlocked(book, self.wins(p)):
            return ui.battle(p, "🔒 هنوز باز نشده.")
        new, log, status = books.cast(battle, book, slot, level, engine.max_hp(level))
        if status == "refused":
            return ui.battle(p, log)
        change = {"$set": {"v2.battle": new if status == "fight" else None}}
        if status == "won":
            new_level, xp, got, gold = engine.reward(
                level, p.get("experience", 0), new["foe_level"])
            change["$set"] |= {"level": new_level, "experience": xp}
            change["$inc"] = {"gold": gold, f"v2.mastery.{book}": 1}
            log += f"\n\n🎉 بردی! +{got} XP، +{gold} سکه، +۱ مستری"
            if new_level > level:
                log += f"\n⭐ لول آپ! رسیدی به {new_level}"
        result = await self.players.update_one(
            {"telegram_id": uid, "v2.battle.id": battle_id, "v2.battle.turn": int(turn)}, change)
        p = await self.load(uid)
        if result.modified_count and status == "fight":
            return ui.battle(p, log)
        if status == "lost":
            log += "\n\n💀 شکست خوردی."
        return ui.home(p, uid in self.admin.ids, log if result.modified_count else "")

    def duel_screen(self, d: dict, side: int, note: str = ""):
        if d["state"] == "done":
            result = "🏆 بردی!" if d["winner"] == side else "💀 باختی."
            return ui.card("⚔️ پایان دوئل", f"{note}\n\n{result}", ui.BACK)
        me, foe = d["p"][side], d["p"][1 - side]
        body = (f"{note}\n\n" if note else "") + (
            f"{foe['name']}  {label(foe['book'])}\n{ui.bar(foe['hp'], 200)} {foe['hp']}\n\n"
            f"تو  {label(me['book'])}\n{ui.bar(me['hp'], 200)} {me['hp']}   🔷 {me['mana']}\n\n"
            + ("🟢 نوبت توئه" if d["turn"] == side else "⏳ نوبت حریف"))
        tag = f"{d['_id']}:{d['n']}"
        rows = []
        if d["turn"] == side:
            rows = [[("🗡 حمله", f"dm:9:{tag}")]] + [
                [(f"{books.BOOKS[me['book']]['skills'][s][0]} ({books.COSTS[s]})",
                  f"dm:{s}:{tag}")] for s in me["slots"]]
        else:
            rows = [[("🔄 تازه‌سازی", "duel"), ("⌛ حریف غیبش زده", f"dt:{tag}")]]
        return ui.card("⚔️ دوئل", body, *rows, [("🏳 تسلیم", f"dq:{tag}")])

    async def finish(self, d: dict) -> None:
        for side, fighter in enumerate(d["p"]):
            result = "win" if side == d["winner"] else "loss"
            await self.players.update_one(
                {"telegram_id": fighter["id"], "v2.duel": d["_id"]},
                {"$set": {"v2.duel": None}, "$inc": {f"v2.duels.{result}": 1}})

    async def notify(self, d: dict, side: int, note: str) -> None:
        try:
            await self.send(d["p"][side]["id"], *self.duel_screen(d, side, note))
        except Exception:
            logging.exception("could not notify duel player")

    def fighter(self, p: dict) -> dict:
        # Equal HP and power for everyone: paid books change the moves, not the numbers.
        return {"id": p["telegram_id"], "name": p.get("name", "جادوگر"), "book": p["v2"]["book"],
                "slots": books.unlocked(p["v2"]["book"], self.wins(p)), "hp": 200, "mana": 60}

    async def duel(self, p: dict, data: str):
        uid = p["telegram_id"]
        mine = p["v2"].get("duel")
        d = await self.duels.find_one({"_id": mine}) if mine else None
        if d and d["state"] in ("done", "cancel"):
            d = None
        if d and d["state"] == "wait":
            if data == "dx":
                gone = await self.duels.update_one(
                    {"_id": d["_id"], "state": "wait"}, {"$set": {"state": "cancel"}})
                if gone.modified_count:
                    await self.players.update_one(
                        {"telegram_id": uid}, {"$set": {"v2.duel": None}})
                    return ui.card("⚔️ دوئل", "جستجو لغو شد.", ui.BACK)
            return ui.card("⚔️ دوئل", "دنبال حریفیم… وقتی پیدا شه خبرت می‌کنم.",
                           [("✖️ لغو", "dx")], ui.BACK)
        if d is None:
            if data != "dfind":
                return ui.card("⚔️ دوئل", "مبارزه‌ی زنده با بازیکن واقعی.\n"
                               "جان و قدرت پایه برای همه برابره.",
                               [("🔎 پیدا کردن حریف", "dfind")], ui.BACK)
            other = await self.duels.find_one({"state": "wait"})
            if other:
                second = self.fighter(p)
                joined = await self.duels.update_one(
                    {"_id": other["_id"], "state": "wait"},
                    {"$set": {"state": "play", "p": [other["p"][0], second], "turn": 0,
                              "n": 0, "at": time.time()}})
                if joined.modified_count:
                    await self.players.update_one(
                        {"telegram_id": uid}, {"$set": {"v2.duel": other["_id"]}})
                    d = await self.duels.find_one({"_id": other["_id"]})
                    await self.notify(d, 0, "حریف پیدا شد!")
                    return self.duel_screen(d, 1, "دوئل شروع شد!")
            duel_id = secrets.token_hex(6)
            await self.duels.update_one(
                {"_id": duel_id},
                {"$setOnInsert": {"state": "wait", "p": [self.fighter(p)]}}, upsert=True)
            await self.players.update_one({"telegram_id": uid}, {"$set": {"v2.duel": duel_id}})
            return ui.card("⚔️ دوئل", "دنبال حریفیم…", [("✖️ لغو", "dx")], ui.BACK)

        side = 0 if d["p"][0]["id"] == uid else 1
        parts = data.split(":")
        if parts[-2:] != [d["_id"], str(d["n"])]:
            return self.duel_screen(d, side)
        me, foe = dict(d["p"][side]), dict(d["p"][1 - side])
        note, winner = "", None
        if parts[0] == "dq":
            winner, note = 1 - side, "یک نفر تسلیم شد."
        elif parts[0] == "dt" and d["turn"] != side and time.time() - d["at"] > DUEL_TIMEOUT:
            winner, note = side, "وقت حریف تموم شد."
        elif parts[0] == "dm" and d["turn"] == side:
            slot = int(parts[1])
            if slot == 9:
                name, kind, cost = "حمله", "a", 0
            elif slot in me["slots"]:
                (name, kind), cost = books.BOOKS[me["book"]]["skills"][slot], books.COSTS[slot]
            else:
                return self.duel_screen(d, side)
            if me["mana"] < cost:
                return self.duel_screen(d, side, "مانا کافی نیست.")
            base = 18 if slot == 9 else 24 + cost // 3
            damage, heal, block = books.effect(kind, base, 200)
            heal //= 2
            damage = damage * (100 - foe.pop("guard", 0)) // 100
            me["mana"] = min(100, me["mana"] - cost + 15)
            me["hp"] = min(200, me["hp"] + heal)
            me["guard"] = block * 2 // 3
            foe["hp"] = max(0, foe["hp"] - damage)
            note = f"{me['name']} «{name}»: {damage} آسیب"
            winner = side if foe["hp"] == 0 else None
        else:
            return self.duel_screen(d, side)
        players = [me, foe] if side == 0 else [foe, me]
        change = {"p": players, "turn": 1 - side, "n": d["n"] + 1, "at": time.time()}
        if winner is not None:
            change |= {"state": "done", "winner": winner}
        done = await self.duels.update_one(
            {"_id": d["_id"], "n": d["n"], "state": "play"}, {"$set": change})
        d = await self.duels.find_one({"_id": d["_id"]})
        if not done.modified_count:
            return self.duel_screen(d, side)
        if winner is not None:
            await self.finish(d)
        await self.notify(d, 1 - side, note)
        return self.duel_screen(d, side, note)

    async def valid_payment(self, uid: int, payload: str, currency: str, amount: int) -> bool:
        key = payload.removeprefix("g:")
        if currency != "XTR" or key not in books.BOOKS:
            return False
        p = await self.load(uid)
        price = books.TIERS[books.BOOKS[key]["tier"]][4]
        return bool(price) and amount == price and key not in p["v2"].get("owned", [key])

    async def fulfil(self, uid: int, payload: str, amount: int, charge: str):
        key = payload.removeprefix("g:")
        try:
            await self.payments.insert_one(
                {"_id": charge, "telegram_id": uid, "book": key, "stars": amount})
        except DuplicateKeyError:
            pass  # A redelivered update: adding to the set again is harmless.
        row = await self.payments.find_one({"_id": charge})
        if not row.get("refunded"):
            await self.players.update_one(
                {"telegram_id": uid}, {"$addToSet": {"v2.owned": key}})
        return ui.card("✅ خرید موفق", f"{label(key)} به کتابخانه‌ات اضافه شد.",
                       [("✅ انتخاب", f"bkuse:{key}")], ui.BACK)

    async def refund(self, actor: int, command: str, call) -> str:
        parts = command.split()
        if actor not in self.admin.ids or len(parts) != 2:
            return "استفاده (فقط ادمین): /refund شناسه_تراکنش"
        row = await self.payments.find_one({"_id": parts[1]})
        if not row or row.get("refunded"):
            return "تراکنش پیدا نشد یا قبلاً برگشت خورده."
        await call(row["telegram_id"], parts[1])
        await self.payments.update_one({"_id": parts[1]}, {"$set": {"refunded": True}})
        p = await self.load(row["telegram_id"])
        owned = [k for k in p["v2"]["owned"] if k != row["book"]]
        change = {"v2.owned": owned}
        if p["v2"]["book"] == row["book"]:
            change["v2.book"] = owned[0]
        await self.players.update_one({"telegram_id": row["telegram_id"]}, {"$set": change})
        return "استارز برگشت خورد."


def dispatcher_for(game: Extended, bot):
    dispatcher = build_dispatcher(game)

    @dispatcher.pre_checkout_query()
    async def checkout(query: PreCheckoutQuery) -> None:
        ok = await game.valid_payment(query.from_user.id, query.invoice_payload,
                                      query.currency, query.total_amount)
        await query.answer(ok=ok, error_message=None if ok else "این خرید معتبر نیست.")

    @dispatcher.message(F.successful_payment)
    async def paid(message: Message) -> None:
        pay = message.successful_payment
        text, keys = await game.fulfil(message.from_user.id, pay.invoice_payload,
                                       pay.total_amount, pay.telegram_payment_charge_id)
        await message.answer(text, reply_markup=keys)

    async def refund(message: Message) -> None:
        async def call(uid: int, charge: str) -> None:
            await bot.refund_star_payment(user_id=uid, telegram_payment_charge_id=charge)
        await message.answer(await game.refund(message.from_user.id, message.text, call))

    # Registered first so the base catch-all text handler does not swallow it.
    dispatcher.message.register(refund, F.chat.type == "private", F.text.startswith("/refund"))
    handlers = dispatcher.message.handlers
    handlers.insert(0, handlers.pop())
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
            chat_id=uid, title=title, description="گریمور دائمی در RAZEN", payload=payload,
            provider_token="", currency="XTR", prices=[LabeledPrice(label=title, amount=price)])

    admin = Admin(database, set(settings.admin_id_set) | {int(settings.owner_id)},
                  bot.send_message)
    game = Extended(database, admin, send, invoice)
    try:
        await database["players"].create_index([("telegram_id", ASCENDING)], unique=True)
        await database["players"].create_index([("name_normalized", ASCENDING)], unique=True)
        await dispatcher_for(game, bot).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
