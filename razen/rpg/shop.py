"""Telegram Stars shop: the legend wheel on top of the direct book purchases."""

import asyncio
import logging
import secrets

from aiogram import Bot
from aiogram.types import LabeledPrice
from pymongo import ASCENDING, AsyncMongoClient

from razen.config import get_settings
from razen.rpg import books, ui
from razen.rpg.admin import Admin
from razen.rpg.awakening import Awakening
from razen.rpg.extended import dispatcher_for, label

WHEEL = "wheel"
TERMS = ("کتاب‌های اپیک، متیک و افسانه‌ای با Telegram Stars فروخته می‌شن. "
         "لجند فقط از گردونه درمیاد: هر چرخش یک لجندِ جدید، با شانس برابر و بدون تکراری. "
         "خریدها دائمی‌ان و قدرت‌ها با مستری باز می‌شن. برای مشکل پرداخت: /paysupport")
LIBRARY = [("‹ کتابخانه", "bk")]


class Shop(Awakening):
    def __init__(self, database, admin, send, invoice):
        super().__init__(database, admin, send, invoice)
        self.lock = asyncio.Lock()

    async def screen(self, uid: int, data: str, text: str | None = None):
        if text and text.startswith("/terms"):
            return ui.card("📜 قوانین خرید", TERMS, ui.BACK)
        return await super().screen(uid, data, text)

    async def library(self, p: dict, data: str):
        uid, owned = p["telegram_id"], p["v2"]["owned"]
        action, _, arg = data.partition(":")
        book = books.BOOKS.get(arg)
        if action in ("bkw", "bkwbuy"):
            return await self.wheel(uid, owned, action == "bkwbuy")
        if action == "bkv" and book and book["tier"] == "l" and arg not in owned:
            skills = "\n".join(f"▫️ {name}" for name, _ in book["skills"])
            return ui.card(label(arg), f"{books.TIERS['l'][0]}  •  فقط از گردونه\n{skills}",
                           [("🎡 گردونه لجند", "bkw")], LIBRARY)
        buyable = book and books.TIERS[book["tier"]][4] and arg not in owned
        if ((action == "bkuse" and arg in owned) or (action == "bkv" and book)
                or (action == "bkbuy" and buyable)):
            return await super().library(p, data)
        rows = [[("🎡 گردونه لجند", "bkw")]]
        rows += [[(f"✅ {label(k)}", f"bkv:{k}")] for k in owned]
        rows += [[(f"⭐{books.TIERS[b['tier']][4]} {label(k)}", f"bkv:{k}")]
                 for k, b in books.BOOKS.items()
                 if books.TIERS[b["tier"]][4] and k not in owned]
        return ui.card("📚 کتابخانه", "کتاب‌های تو و فروشگاه استارز", *rows, ui.BACK)

    async def wheel(self, uid: int, owned: list[str], buy: bool):
        pool = books.wheel_pool(owned)
        if not pool:
            return ui.card("🎡 گردونه لجند", "همه‌ی لجندها رو داری 👑", LIBRARY)
        if buy:
            await self.invoice(uid, "🎡 گردونه لجند", WHEEL, books.WHEEL_PRICE)
            return ui.card("⭐ خرید", "فاکتور Stars برات فرستاده شد.\n" + TERMS, LIBRARY)
        body = (f"هر چرخش یکی از این لجندها، هر کدوم با شانس ۱ از {len(pool)}:\n\n"
                + "\n".join(label(k) for k in pool))
        return ui.card("🎡 گردونه لجند", body,
                       [(f"⭐ چرخش با {books.WHEEL_PRICE} استارز", "bkwbuy")], LIBRARY)

    async def valid_payment(self, uid: int, payload: str, currency: str, amount: int) -> bool:
        if payload != WHEEL:
            return await super().valid_payment(uid, payload, currency, amount)
        owned = (await self.load(uid))["v2"].get("owned")
        return (currency == "XTR" and amount == books.WHEEL_PRICE
                and owned is not None and bool(books.wheel_pool(owned)))

    async def fulfil(self, uid: int, payload: str, amount: int, charge: str):
        if payload != WHEEL:
            return await super().fulfil(uid, payload, amount, charge)
        # The lock stops two paid spins from landing on the same book.
        async with self.lock:
            row = await self.payments.find_one({"_id": charge})
            if not row:
                pool = books.wheel_pool((await self.load(uid))["v2"]["owned"])
                row = {"_id": charge, "telegram_id": uid, "stars": amount,
                       "book": secrets.choice(pool) if pool else None}
                await self.payments.insert_one(row)
            key = row["book"]
            if key and not row.get("refunded"):
                await self.players.update_one(
                    {"telegram_id": uid}, {"$addToSet": {"v2.owned": key}})
        if not key:
            return ui.card("💳 پشتیبانی پرداخت",
                           "لجند جدیدی نمونده بود. برای برگشت استارز /paysupport رو بزن.", ui.BACK)
        if row.get("refunded"):
            return ui.card("💳 پرداخت", "این تراکنش برگشت خورده.", ui.BACK)
        return ui.card("🎡 گردونه چرخید!", f"👑 {label(key)} مال تو شد.",
                       [("✅ انتخاب", f"bkuse:{key}")], ui.BACK)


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
    game = Shop(database, admin, send, invoice)
    try:
        await database["players"].create_index([("telegram_id", ASCENDING)], unique=True)
        await database["players"].create_index([("name_normalized", ASCENDING)], unique=True)
        await dispatcher_for(game, bot).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
