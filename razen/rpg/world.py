"""Black Clover hub: grouped panels, ranks, squads and the daily reward."""

import logging
from datetime import UTC, datetime

from aiogram import Bot
from aiogram.types import LabeledPrice
from pymongo import ASCENDING, AsyncMongoClient

from razen.config import get_settings
from razen.rpg import books, engine, ui
from razen.rpg.admin import Admin
from razen.rpg.extended import dispatcher_for, label
from razen.rpg.shop import Shop

ui.COLORS += (("primary", ("hub:",)),)
DAILY_GOLD = 50
HOME_TITLE = "🍀 RAZEN"
RANKS = ((1, "کارآموز"), (3, "شوالیه‌ی درجه ۵"), (6, "شوالیه‌ی درجه ۴"),
         (10, "شوالیه‌ی درجه ۳"), (15, "شوالیه‌ی درجه ۲"), (20, "شوالیه‌ی درجه ۱"),
         (30, "کاپیتان"), (50, "امپراتور جادو"))
SQUADS = {
    "bull": ("🐂 گاو سیاه", "کاپیتان یامی. از حد خودت رد شو."),
    "dawn": ("🌅 سپیده‌دم طلایی", "کاپیتان ویلیام. برترین‌های پادشاهی."),
    "lion": ("🦁 شیر سرخ", "شعله‌ای که خاموش نمی‌شه."),
    "eagle": ("🦅 عقاب نقره‌ای", "کاپیتان نوزل. غرور و اشرافیت."),
    "rose": ("🌹 رز آبی", "کاپیتان شارلوت. ظریف و مرگبار."),
}
BACK = [("‹ مقر اصلی", "home")]


def rank(level: int) -> str:
    return [name for need, name in RANKS if level >= need][-1]


def next_rank(level: int) -> str:
    for need, name in RANKS:
        if level < need:
            return f"{name} (لول {need})"
    return "قله رو فتح کردی 👑"


def hub(p: dict, is_admin: bool, note: str = ""):
    level, book = p.get("level", 1), p["v2"]["book"]
    squad = SQUADS.get(p["v2"].get("squad"), ("بدون جوخه",))[0]
    xp, need = p.get("experience", 0), engine.xp_needed(level)
    body = (f"{note}\n\n" if note else "") + (
        f"🧙 {p.get('name', 'جادوگر')}  •  {rank(level)}\n"
        f"{ui.KINGDOMS.get(p.get('region'), '—')}  |  {squad}\n"
        f"📖 {label(book)}\n\n"
        f"⭐ لول {level}   {ui.bar(xp, need)}  {xp}/{need}\n"
        f"❤️ {engine.max_hp(level)}   💰 {p.get('gold', 0)}   🧪 {p['v2'].get('potions', 0)}")
    fight = (("⚔️ ادامه‌ی نبرد", "resume") if p["v2"].get("battle")
             else ("🗺 ماجراجویی", "map"))
    rows = [[fight],
            [("🧙 جادوگر من", "hub:me"), ("📚 برج گریمور", "hub:book")],
            [("🏟 میدان نبرد", "hub:war"), ("🏰 جوخه‌ها", "hub:squad")],
            [("🏙 پایتخت", "hub:town"), ("🎁 پاداش روزانه", "hub:daily")]]
    if is_admin:
        rows.append([("👑 مدیریت", "adm:home")])
    return ui.card(HOME_TITLE, body, *rows)


class World(Shop):
    async def screen(self, uid: int, data: str, text: str | None = None):
        is_admin = uid in self.admin.ids
        if data.startswith("hub:"):
            base = await super().screen(uid, "home")
            if not base[0].startswith(HOME_TITLE):
                return base  # registration, ban or maintenance
            return await self.page(await self.load(uid), data, is_admin)
        new_player = bool((await self.load(uid))["v2"].get("reg"))
        result = await super().screen(uid, data, text)
        if not result[0].startswith(HOME_TITLE):
            return result
        p = await self.load(uid)
        if new_player:
            return self.ceremony(p)
        # Keep any battle or reward message that sat above the old status block.
        body = result[0].split(f"\n{ui.LINE}\n", 1)[1]
        note = body.rpartition("\n\n")[0]
        return hub(p, is_admin, note)

    def ceremony(self, p: dict):
        book = books.BOOKS[p["v2"]["book"]]
        skills = "\n".join(f"▫️ {name}" for name, _ in book["skills"])
        body = (f"کتاب توی دستت باز می‌شه و صفحه‌هاش می‌درخشن...\n\n"
                f"✨ {label(p['v2']['book'])} ✨\n{books.TIERS[book['tier']][0]}\n\n"
                f"طلسم‌هایی که با مستری باز می‌شن:\n{skills}\n\n"
                f"{p['name']}، راه امپراتور جادو از همین‌جا شروع می‌شه.")
        return ui.card("📖 گریمور تو رو انتخاب کرد", body,
                       [("🏰 انتخاب جوخه", "hub:squad")], [("🍀 ورود به دنیا", "home")])

    async def page(self, p: dict, data: str, is_admin: bool):
        uid, level = p["telegram_id"], p.get("level", 1)
        _, name, *arg = data.split(":")
        if name == "me":
            duels = p["v2"].get("duels", {})
            body = (f"مقام: {rank(level)}\nمقام بعدی: {next_rank(level)}\n\n"
                    f"⚔️ برد {duels.get('win', 0)}  •  باخت {duels.get('loss', 0)}\n"
                    f"📖 مستری فعلی: {self.wins(p)}")
            return ui.card("🧙 جادوگر من", body, [("👤 پروفایل کامل", "me")], BACK)
        if name == "book":
            body = (f"گریمور فعال: {label(p['v2']['book'])}\n"
                    f"کتاب‌های تو: {len(p['v2']['owned'])} از {len(books.BOOKS)}")
            return ui.card("📚 برج گریمور", body,
                           [("📚 کتابخانه", "bk"), ("🎡 گردونه لجند", "bkw")], BACK)
        if name == "war":
            return ui.card("🏟 میدان نبرد", "با هیولاها بجنگ یا جادوگرها رو به دوئل بکش.",
                           [("🗺 ماجراجویی", "map"), ("⚔️ دوئل", "duel")],
                           [("🏆 برترین‌ها", "top")], BACK)
        if name == "town":
            return ui.card("🏙 پایتخت پادشاهی", "بازار شلوغه و بوی معجون میاد.",
                           [("🧪 مغازه", "shop"), ("❔ راهنما", "help")], BACK)
        if name == "daily":
            today = datetime.now(UTC).date().isoformat()
            got = await self.players.update_one(
                {"telegram_id": uid, "v2.daily": {"$ne": today}},
                {"$set": {"v2.daily": today}, "$inc": {"gold": DAILY_GOLD}})
            note = (f"🎁 +{DAILY_GOLD} سکه گرفتی!" if got.modified_count
                    else "امروز گرفتیش. فردا برگرد.")
            return hub(await self.load(uid), is_admin, note)
        if name == "squad":
            if arg and arg[0] in SQUADS:
                await self.players.update_one(
                    {"telegram_id": uid}, {"$set": {"v2.squad": arg[0]}})
                return hub(await self.load(uid), is_admin, f"به {SQUADS[arg[0]][0]} خوش اومدی!")
            body = "\n\n".join(f"{title}\n{about}" for title, about in SQUADS.values())
            rows = [[(title, f"hub:squad:{key}")] for key, (title, _) in SQUADS.items()]
            return ui.card("🏰 جوخه‌های شوالیه‌ی جادو", body, *rows, BACK)
        return hub(p, is_admin)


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
    game = World(database, admin, send, invoice)
    try:
        await database["players"].create_index([("telegram_id", ASCENDING)], unique=True)
        await database["players"].create_index([("name_normalized", ASCENDING)], unique=True)
        await dispatcher_for(game, bot).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
