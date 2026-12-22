"""Returning-player ceremony, RZN tokens, arc bosses and squad perks."""

import logging

from aiogram import Bot
from aiogram.types import LabeledPrice
from pymongo import ASCENDING, AsyncMongoClient
from pymongo.errors import DuplicateKeyError

from razen.config import get_settings
from razen.rpg import books, engine, signup, ui, world
from razen.rpg.admin import Admin
from razen.rpg.extended import dispatcher_for, label

SPIN_COST = 100  # RZN for one legend
DAILY_TOKENS = 5
# key: (title, boss, min level, foe level, HP, RZN on first clear, story)
ARCS = {
    "dungeon": ("🏛 سیاه‌چال", "مارس، جنگجوی الماس", 1, 2, 120, 15,
                "تو عمق سیاه‌چال، یه سرباز الماس راه گنج رو بسته."),
    "sun": ("🌑 چشم خورشید نیمه‌شب", "وتو", 5, 6, 260, 25,
            "پایتخت در آتیشه. یکی از چشم سوم‌ها سر راهته."),
    "spade": ("♠️ قلمرو خاج", "دانته زوگراتیس", 10, 12, 480, 40,
              "جاذبه سنگین می‌شه. شیطان‌دار خاج منتظرته."),
}
PERKS = {
    "bull": "جان دشمن ۱۰٪ کمتر",
    "dawn": "هر برد ۱۰ سکه اضافه",
    "lion": "شروع نبرد با ۲۰ مانای اضافه",
    "eagle": "دشمن نبرد رو با گارد باز شروع می‌کنه",
    "rose": "۵ توکن اضافه از هر باس",
}
STORY_BACK = [("‹ داستان", "hub:story")]


def perk(battle: dict, squad: str | None) -> dict:
    """Apply the squad's start-of-battle bonus and lock the squad for this battle."""
    b = dict(battle) | {"squad": squad}
    if squad == "bull":
        b["enemy_hp"] = b["enemy_max"] * 9 // 10
    elif squad == "lion":
        b["mana"] += 20
    elif squad == "eagle":
        b["intent"] = "open"
    return b


class Story(world.World):
    async def load(self, uid: int) -> dict:
        """Send players from before the story through the ceremony once."""
        p = await super().load(uid)
        v2 = p["v2"]
        if "level" in p and not any(v2.get(k) for k in ("reg", "seen", "battle", "duel")):
            await self.players.update_one({"telegram_id": uid}, {"$set": {
                "v2.reg": {"step": "name", "returning": True}, "v2.seen": True}})
            p = await super().load(uid)
        return p

    async def returning(self, p: dict, data: str, text: str | None):
        """Handle the steps where an old account differs. None means use the normal flow."""
        reg, key = p["v2"]["reg"], {"telegram_id": p["telegram_id"]}
        note = ""
        if data == "reg:restart":
            reg = {"step": "name", "returning": True}
        elif (reg["step"] == "name" and text
              and " ".join(text.split()).casefold() == p.get("name_normalized")):
            reg = reg | {"name": p["name"], "step": "region"}
        elif reg["step"] == "tower" and data == "reg:ok":
            # Level, XP and gold stay as they were.
            try:
                await self.players.update_one(key, {"$set": {
                    "name": reg["name"], "name_normalized": reg["name"].casefold(),
                    "region": reg["region"], "combat_style": reg["style"], "v2.reg": None}})
                return self.ceremony(await self.load(p["telegram_id"]))
            except DuplicateKeyError:
                reg = {"step": "name", "returning": True}
                note = "این اسم همین الان گرفته شد."
        else:
            return None
        await self.players.update_one(key, {"$set": {"v2.reg": reg}})
        return signup.prompt(reg, note)

    async def screen(self, uid: int, data: str, text: str | None = None):
        p = await self.load(uid)
        reg = p["v2"].get("reg")
        if reg and reg.get("returning") and not p.get("moderation", {}).get("banned"):
            special = await self.returning(p, data, text)
            if special:
                return special
        elif reg and reg["step"] == "tower" and data == "reg:ok":
            await self.players.update_one({"telegram_id": uid}, {"$set": {"v2.seen": True}})
        old = p["v2"].get("battle")
        result = await super().screen(uid, data, text)
        p = await self.load(uid)
        if p["v2"].get("reg"):
            return result
        battle = p["v2"].get("battle")
        squad = p["v2"].get("squad")
        if not old and battle and battle["turn"] == 0 and data.startswith("go:"):
            return await self.open_battle(uid, battle, squad)
        if old and not battle and data.startswith(("act:", "ab:")):
            result = await self.spoils(uid, old, old.get("squad"), result)
        if result[0].startswith(world.HOME_TITLE):
            return self.with_story(await self.load(uid), result)
        return result

    async def open_battle(self, uid: int, battle: dict, squad: str | None):
        await self.players.update_one(
            {"telegram_id": uid, "v2.battle.id": battle["id"], "v2.battle.turn": 0},
            {"$set": {"v2.battle": perk(battle, squad)}})
        p = await self.load(uid)
        return self.awaken_buttons(p, self.decorate(p, ui.battle(p)))

    async def spoils(self, uid: int, old: dict, squad: str | None, result):
        """Pay squad and boss bonuses once per won battle."""
        # The home card only says this after a real victory.
        if "🎉" not in result[0]:
            return result
        notes = []
        gold = 10 if squad == "dawn" else 0
        paid = await self.players.update_one(
            {"telegram_id": uid, "v2.last_win": {"$ne": old["id"]}},
            {"$set": {"v2.last_win": old["id"]}, "$inc": {"gold": gold}})
        if paid.modified_count and gold:
            notes.append(f"🌅 پاداش جوخه: +{gold} سکه")
        boss = old.get("boss")
        if boss:
            tokens = ARCS[boss][5] + (5 if squad == "rose" else 0)
            cleared = await self.players.update_one(
                {"telegram_id": uid, "v2.bosses": {"$ne": boss}},
                {"$addToSet": {"v2.bosses": boss}, "$inc": {"v2.tokens": tokens}})
            if cleared.modified_count:
                notes.append(f"🏆 {ARCS[boss][0]} فتح شد! +{tokens} 💠 RZN")
        if not notes:
            return result
        head, body = result[0].split(f"\n{ui.LINE}\n", 1)
        return f"{head}\n{ui.LINE}\n" + "\n".join(notes) + f"\n{body}", result[1]

    def with_story(self, p: dict, screen):
        rows = [[(b.text, b.callback_data) for b in row] for row in screen[1].inline_keyboard]
        rows.insert(1, [("📜 داستان و باس‌ها", "hub:story"), ("💠 توکن", "hub:token")])
        body = screen[0].split(f"\n{ui.LINE}\n", 1)[1]
        return ui.card(world.HOME_TITLE, f"{body}\n💠 {p['v2'].get('tokens', 0)} RZN", *rows)

    async def page(self, p: dict, data: str, is_admin: bool):
        """Hub pages. Home cards get their story row later, in screen()."""
        uid, level = p["telegram_id"], p.get("level", 1)
        _, name, *arg = data.split(":")
        cleared = p["v2"].get("bosses", [])
        tokens, squad = p["v2"].get("tokens", 0), p["v2"].get("squad")
        if name == "story":
            rows, lines, opened = [], [], True
            for key, (title, boss, need, _, _, reward, story) in ARCS.items():
                ready = opened and level >= need
                mark = "✅" if key in cleared else "⚔️" if ready else "🔒"
                lines.append(f"{mark} {title} • لول {need} • {reward} 💠\n{story}")
                if ready:
                    rows.append([(f"{title}: {boss}", f"hub:boss:{key}")])
                opened = key in cleared
            return ui.card("📜 داستان", "\n\n".join(lines), *rows, world.BACK)
        if name == "boss" and arg and arg[0] in ARCS:
            keys = list(ARCS)
            index = keys.index(arg[0])
            _, boss, need, foe, hp, *_ = ARCS[arg[0]]
            if level < need or (index and keys[index - 1] not in cleared):
                return ui.card("🔒 قفل", "اول آرک قبلی رو تموم کن و لولت رو برسون.", STORY_BACK)
            if not p["v2"].get("battle"):
                battle = engine.new_battle("forest", level) | {
                    "enemy": boss, "boss": arg[0], "foe_level": foe,
                    "enemy_hp": hp, "enemy_max": hp}
                await self.players.update_one(
                    {"telegram_id": uid, "v2.battle": None},
                    {"$set": {"v2.battle": perk(battle, squad)}})
                p = await self.load(uid)
            return self.awaken_buttons(p, self.decorate(p, ui.battle(p)))
        if name in ("token", "spin"):
            note = ""
            if name == "spin":
                pool = books.wheel_pool(p["v2"]["owned"])
                if pool:
                    won = books.secrets.choice(pool)
                    paid = await self.players.update_one(
                        {"telegram_id": uid, "v2.tokens": {"$gte": SPIN_COST},
                         "v2.owned": {"$ne": won}},
                        {"$inc": {"v2.tokens": -SPIN_COST}, "$addToSet": {"v2.owned": won}})
                    note = (f"👑 {label(won)} مال تو شد!\n\n" if paid.modified_count
                            else "توکن کافی نداری.\n\n")
                else:
                    note = "همه‌ی لجندها رو داری.\n\n"
                tokens = (await self.load(uid))["v2"].get("tokens", 0)
            body = (f"{note}موجودی: {tokens} 💠 RZN\n\n"
                    f"راه گرفتن: پاداش روزانه ({DAILY_TOKENS}) و اولین برد هر باس.\n"
                    f"یک لجند تصادفی: {SPIN_COST} RZN")
            return ui.card("💠 توکن RAZEN", body,
                           [("🎡 چرخش با توکن", "hub:spin")], world.BACK)
        if name == "daily":
            before = p["v2"].get("daily")
            result = await super().page(p, data, is_admin)
            if (await self.load(uid))["v2"].get("daily") != before:
                await self.players.update_one(
                    {"telegram_id": uid}, {"$inc": {"v2.tokens": DAILY_TOKENS}})
            return result
        result = await super().page(p, data, is_admin)
        if name == "squad" and not arg:
            perks = "\n".join(f"{world.SQUADS[k][0]}: {v}" for k, v in PERKS.items())
            body = result[0].split(f"\n{ui.LINE}\n", 1)[1]
            rows = [[(b.text, b.callback_data) for b in r] for r in result[1].inline_keyboard]
            return ui.card("🏰 جوخه‌ها", f"{body}\n\n✨ بونوس‌ها\n{perks}", *rows)
        return result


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
    game = Story(database, admin, send, invoice)
    try:
        await database["players"].create_index([("telegram_id", ASCENDING)], unique=True)
        await database["players"].create_index([("name_normalized", ASCENDING)], unique=True)
        await dispatcher_for(game, bot).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
