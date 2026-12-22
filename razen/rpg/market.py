"""Item market, inventory, catalogue dungeons and bosses."""

import logging
import secrets
import time

from aiogram import Bot
from aiogram.types import LabeledPrice
from pymongo import ASCENDING, AsyncMongoClient
from pymongo.errors import DuplicateKeyError

from razen.config import get_settings
from razen.data import content_catalog as catalog
from razen.rpg import engine, gear, ui
from razen.rpg.admin import Admin
from razen.rpg.extended import dispatcher_for
from razen.rpg.story import Story, perk

MONEY = {"gold": ("gold", "💰"), "rzn": ("v2.tokens", "💠"), "stars": (None, "⭐")}
FEE = 5  # percent kept from a player-to-player sale
HOME = [("‹ بازار", "hub:mk")]
PVE = [("‹ دانجن و باس", "hub:pve")]
FULL = {"v2.items.99": {"$exists": False}}


def short(item: dict) -> str:
    return (f"{gear.SLOT_NAMES[item['slot']]} {item['name_fa'].split()[1]} "
            f"{catalog.RANKS_FA[item['rank_index']]} +{gear.power(item)}")


def pager(prefix: str, page: int, total: int) -> list[tuple[str, str]]:
    row = [("◀️", f"{prefix}:{page - 1}")] if page > 0 else []
    if (page + 1) * gear.PAGE < total:
        row.append(("▶️", f"{prefix}:{page + 1}"))
    return row


class Market(Story):
    def __init__(self, database, admin, send, invoice):
        super().__init__(database, admin, send, invoice)
        self.listings = database["listings"]

    def with_story(self, p: dict, screen):
        text, keys = super().with_story(p, screen)
        rows = [[(b.text, b.callback_data) for b in row] for row in keys.inline_keyboard]
        rows.insert(2, [("🛒 بازار", "hub:mk"), ("🎒 کوله", "hub:inv:0")])
        rows.insert(3, [("🗝 دانجن و باس", "hub:pve")])
        title, body = text.split(f"\n{ui.LINE}\n", 1)
        return ui.card(title, body, *rows)

    def fight_screen(self, p: dict, log: str = ""):
        return self.awaken_buttons(p, self.decorate(p, ui.battle(p, log)))

    # ---------- battles ----------

    async def screen(self, uid: int, data: str, text: str | None = None):
        old = None
        if data.startswith(("act:", "ab:")):
            old = (await self.load(uid))["v2"].get("battle")
        result = await super().screen(uid, data, text)
        if not old:
            return result
        p = await self.load(uid)
        battle = p["v2"].get("battle")
        if p["v2"].get("reg"):
            return result
        if battle and (battle["id"], battle["turn"]) == (old["id"], old["turn"] + 1):
            return await self.gear_turn(p, old, battle, result)
        if not battle and "🎉" in result[0]:
            return await self.cleared(p, old, result)
        return result

    async def gear_turn(self, p: dict, old: dict, new: dict, result):
        attack, defense = gear.bonus(p["v2"].get("gear", {}))
        if not attack and not defense:
            return result
        dealt = max(0, old["enemy_hp"] - new["enemy_hp"])
        taken = max(0, old["hp"] - new["hp"])
        better = dict(new)
        # Gear never finishes a fight, so rewards are paid in one place only.
        better["enemy_hp"] = max(1, new["enemy_hp"] - dealt * attack // 100)
        better["hp"] = min(engine.max_hp(p.get("level", 1)), new["hp"] + taken * defense // 100)
        await self.players.update_one(
            {"telegram_id": p["telegram_id"], "v2.battle.id": new["id"],
             "v2.battle.turn": new["turn"]}, {"$set": {"v2.battle": better}})
        log = result[0].split(f"\n{ui.LINE}\n", 1)[1].split("👹")[0].strip()
        return self.fight_screen(await self.load(p["telegram_id"]), log)

    async def cleared(self, p: dict, old: dict, result):
        """Advance a dungeon or pay a catalogue boss after a victory."""
        uid, squad = p["telegram_id"], old.get("squad")
        once = {"telegram_id": uid, "v2.last_stage": {"$ne": old["id"]}}
        mark = {"v2.last_stage": old["id"]}
        note = ""
        if old.get("dungeon"):
            d = gear.dungeon(old["dungeon"])
            stage = old["stage"] + 1
            if stage <= d["stages"]:
                top = engine.max_hp(p.get("level", 1))
                battle = perk(self.stage_battle(d, stage, p), squad)
                battle["hp"] = min(top, old["hp"] + top // 5)
                moved = await self.players.update_one(
                    once | {"v2.battle": None}, {"$set": mark | {"v2.battle": battle}})
                if moved.modified_count:
                    log = f"✅ مرحله {old['stage']} از {d['stages']} پاک شد."
                    return self.fight_screen(await self.load(uid), log)
                return result
            paid = await self.players.update_one(
                once, {"$set": mark, "$inc": {"gold": d["gold"]}})
            if paid.modified_count:
                note = f"🗝 دانجن فتح شد! +{d['gold']} سکه"
                if secrets.randbelow(100) < 60:
                    note += await self.loot(uid, d["tier"])
        elif old.get("cboss"):
            b = gear.boss(old["cboss"])
            tokens = 5 + b["tier"] + (5 if squad == "rose" else 0)
            first = await self.players.update_one(
                {"telegram_id": uid, "v2.cbosses": {"$ne": b["index"]}},
                {"$addToSet": {"v2.cbosses": b["index"]}, "$inc": {"v2.tokens": tokens}})
            if first.modified_count:
                note = f"🏆 اولین شکست {b['title']}! +{tokens} 💠"
                note += await self.loot(uid, b["tier"])
            elif secrets.randbelow(100) < 35:
                note = "🎁 غنیمت باس" + await self.loot(uid, b["tier"])
        if not note:
            return result
        title, body = result[0].split(f"\n{ui.LINE}\n", 1)
        return f"{title}\n{ui.LINE}\n{note}\n{body}", result[1]

    async def loot(self, uid: int, tier: int) -> str:
        item = catalog.item_by_id(gear.drop(tier))
        got = await self.players.update_one(
            {"telegram_id": uid, "v2.items": {"$ne": item["id"]}} | FULL,
            {"$addToSet": {"v2.items": item["id"]}})
        if got.modified_count:
            return f"\n📦 {short(item)}"
        gold = gear.sell_price(item)
        await self.players.update_one({"telegram_id": uid}, {"$inc": {"gold": gold}})
        return f"\n📦 آیتم تکراری یا کوله‌ی پر: +{gold} سکه"

    def stage_battle(self, d: dict, stage: int, p: dict) -> dict:
        foe = d["need"] + stage // 3
        hp = 45 + foe * 15
        name = secrets.choice(gear.MINIONS)
        if stage == d["stages"]:
            name, hp = gear.boss(int(d["boss_id"][-4:]))["title"], hp * 2
        return engine.new_battle("forest", p.get("level", 1)) | {
            "enemy": name, "foe_level": foe, "enemy_hp": hp, "enemy_max": hp,
            "dungeon": d["index"], "stage": stage}

    async def enter(self, p: dict, cost: int, battle: dict):
        """Spend energy and start the battle in one atomic update."""
        v2, now = p["v2"], time.time()
        current, at = gear.energy(v2, now)
        if current < cost:
            return ui.card("⚡ انرژی کم", f"لازم: {cost}  •  داری: {current}\n"
                           "هر ۳ دقیقه ۱ انرژی پر می‌شه.", PVE)
        await self.players.update_one(
            {"telegram_id": p["telegram_id"], "v2.battle": None,
             "v2.energy": v2.get("energy"), "v2.energy_at": v2.get("energy_at")},
            {"$set": {"v2.battle": perk(battle, v2.get("squad")),
                      "v2.energy": current - cost, "v2.energy_at": at}})
        p = await self.load(p["telegram_id"])
        return self.fight_screen(p) if p["v2"].get("battle") else ui.card(
            "🗝", "دوباره امتحان کن.", PVE)

    # ---------- duels ----------

    def fighter(self, p: dict) -> dict:
        attack, defense = gear.bonus(p["v2"].get("gear", {}))
        return super().fighter(p) | {"atk": attack, "def": defense}

    async def notify(self, d: dict, side: int, note: str) -> None:
        # Called after every move and before the mover's screen is drawn.
        if d["state"] == "play" and d["n"] > 0:
            attacker, target = d["p"][1 - side], d["p"][side]
            dealt = max(0, target.get("seen", 200) - target["hp"])
            extra = dealt * (attacker.get("atk", 0) - target.get("def", 0)) // 100
            target["hp"] = max(1, min(200, target["hp"] - extra))
            target["seen"], attacker["seen"] = target["hp"], attacker["hp"]
            await self.duels.update_one(
                {"_id": d["_id"], "n": d["n"]}, {"$set": {"p": d["p"]}})
        await super().notify(d, side, note)

    # ---------- payments ----------

    async def valid_payment(self, uid: int, payload: str, currency: str, amount: int) -> bool:
        if not payload.startswith("i:"):
            return await super().valid_payment(uid, payload, currency, amount)
        item = catalog.item_by_id(payload[2:])
        v2 = (await self.load(uid))["v2"]
        return bool(item) and currency == "XTR" and amount == gear.prices(item).get(
            "stars") and item["id"] not in v2.get("items", [])

    async def fulfil(self, uid: int, payload: str, amount: int, charge: str):
        if not payload.startswith("i:"):
            return await super().fulfil(uid, payload, amount, charge)
        item = catalog.item_by_id(payload[2:])
        try:
            await self.payments.insert_one(
                {"_id": charge, "telegram_id": uid, "item": item["id"], "stars": amount})
        except DuplicateKeyError:
            pass
        row = await self.payments.find_one({"_id": charge})
        if not row.get("refunded"):
            # Stars items are bound: they cannot be sold or traded.
            await self.players.update_one(
                {"telegram_id": uid},
                {"$addToSet": {"v2.items": item["id"], "v2.bound": item["id"]}})
        return ui.card("✅ خرید موفق", short(item),
                       [("🎒 دیدن آیتم", f"hub:it:{item['id']}")], ui.BACK)

    async def refund(self, actor: int, command: str, call) -> str:
        parts = command.split()
        row = (await self.payments.find_one({"_id": parts[1]})
               if actor in self.admin.ids and len(parts) == 2 else None)
        if not row or "item" not in row or row.get("refunded"):
            return await super().refund(actor, command, call)
        await call(row["telegram_id"], parts[1])
        await self.payments.update_one({"_id": parts[1]}, {"$set": {"refunded": True}})
        p = await self.load(row["telegram_id"])
        item = catalog.item_by_id(row["item"])
        change = {"$pull": {"v2.items": item["id"], "v2.bound": item["id"]}}
        if p["v2"].get("gear", {}).get(item["slot"]) == item["id"]:
            change["$unset"] = {f"v2.gear.{item['slot']}": ""}
        await self.players.update_one({"telegram_id": row["telegram_id"]}, change)
        return "استارز برگشت خورد."

    # ---------- pages ----------

    async def page(self, p: dict, data: str, is_admin: bool):
        _, name, *args = data.split(":")
        if name in ("pve", "dt", "dl", "dg", "bt", "bl", "bo"):
            return await self.pve(p, name, args)
        if name in ("mk", "sh", "it", "buy", "inv", "eq", "un", "sell", "list", "put"):
            return await self.items(p, name, args)
        if name in ("p2p", "lot", "take", "mine", "cancel"):
            return await self.trade(p, name, args)
        return await super().page(p, data, is_admin)

    async def pve(self, p: dict, name: str, args: list[str]):
        level = p.get("level", 1)
        if p["v2"].get("battle"):
            return self.fight_screen(p)
        current = gear.energy(p["v2"], time.time())[0]
        if name == "pve":
            return ui.card("🗝 دانجن و باس", f"⚡ انرژی: {current}/{gear.MAX_ENERGY}",
                           [("🏰 دانجن‌ها", "hub:dt"), ("👹 باس‌ها", "hub:bt")], ui.BACK)
        if name in ("dt", "bt"):
            target = "dl" if name == "dt" else "bl"
            buttons = [
                (f"رده {t}" if level >= gear.tier_level(t) else f"🔒 لول {gear.tier_level(t)}",
                 f"hub:{target}:{t}:0") for t in range(1, 11)]
            rows = [buttons[i:i + 2] for i in range(0, 10, 2)]
            return ui.card("انتخاب رده", f"لول تو: {level}", *rows, PVE)
        if name in ("dl", "bl"):
            tier, page = int(args[0]), int(args[1])
            if level < gear.tier_level(tier):
                return ui.card("🔒 قفل", f"لول {gear.tier_level(tier)} لازمه.", PVE)
            size = 100 if name == "dl" else 40
            start = (tier - 1) * size + 1
            indexes = range(start + page * gear.PAGE,
                            min(start + size, start + (page + 1) * gear.PAGE))
            if name == "dl":
                rows = [[(f"{d['title']}  ⚡{d['cost']}", f"hub:dg:{d['index']}")]
                        for d in map(gear.dungeon, indexes)]
            else:
                done = p["v2"].get("cbosses", [])
                rows = [[(f"{'✅ ' if i in done else ''}{gear.boss(i)['title']}  ⚡20",
                          f"hub:bo:{i}")] for i in indexes]
            nav = pager(f"hub:{name}:{tier}", page, size)
            return ui.card(f"رده {tier}", f"⚡ {current}", *rows, nav, PVE)
        index = int(args[0])
        if name == "dg":
            d = gear.dungeon(index)
            if level < d["need"]:
                return ui.card("🔒 قفل", f"لول {d['need']} لازمه.", PVE)
            return await self.enter(p, d["cost"], self.stage_battle(d, 1, p))
        b = gear.boss(index)
        if level < gear.tier_level(b["tier"]):
            return ui.card("🔒 قفل", "لولت کافی نیست.", PVE)
        battle = engine.new_battle("forest", level) | {
            "enemy": b["title"], "foe_level": b["foe"], "cboss": index,
            "enemy_hp": b["battle_hp"], "enemy_max": b["battle_hp"]}
        return await self.enter(p, 20, battle)

    async def items(self, p: dict, name: str, args: list[str]):
        uid, v2 = p["telegram_id"], p["v2"]
        owned = v2.get("items", [])
        wallet = f"💰 {p.get('gold', 0)}   💠 {v2.get('tokens', 0)}"
        if name == "mk":
            return ui.card("🛒 بازار بزرگ", wallet,
                           [("🏪 فروشگاه بازی", "hub:sh")],
                           [("🤝 بازار بازیکن‌ها", "hub:p2p:0")],
                           [("📋 آگهی‌های من", "hub:mine"), ("🎒 کوله", "hub:inv:0")], ui.BACK)
        if name == "sh" and not args:
            buttons = [(title, f"hub:sh:{i}") for i, title in enumerate(catalog.SLOTS_FA)]
            rows = [buttons[i:i + 2] for i in range(0, 10, 2)]
            return ui.card("🏪 فروشگاه", wallet, *rows, HOME)
        if name == "sh" and len(args) == 1:
            rows = [[(catalog.RANKS_FA[r], f"hub:sh:{args[0]}:{r}:0")] for r in range(10)]
            return ui.card("رده‌ی آیتم", wallet, *rows, [("‹ فروشگاه", "hub:sh")])
        if name == "sh":
            slot, rank, page = map(int, args)
            found = [catalog.item_by_id(gear.item_id(slot, rank, n))
                     for n in range(page * gear.PAGE, min(200, (page + 1) * gear.PAGE))]
            rows = [[(short(i), f"hub:it:{i['id']}")] for i in found]
            nav = pager(f"hub:sh:{slot}:{rank}", page, 200)
            return ui.card("🏪 فروشگاه", f"{wallet}\nصفحه {page + 1}", *rows, nav,
                           [("‹ رده‌ها", f"hub:sh:{slot}")])
        if name == "inv":
            page = int(args[0]) if args else 0
            attack, defense = gear.bonus(v2.get("gear", {}))
            worn = v2.get("gear", {}).values()
            rows = [[(("🟢 " if i in worn else "") + short(catalog.item_by_id(i)), f"hub:it:{i}")]
                    for i in owned[page * gear.PAGE:(page + 1) * gear.PAGE]]
            body = f"{len(owned)}/{gear.MAX_ITEMS} آیتم\n⚔️ +{attack}٪   🛡 {defense}٪"
            return ui.card("🎒 کوله", body, *rows, pager("hub:inv", page, len(owned)), HOME)
        if name == "buy":
            return await self.buy(p, args[0], args[1])
        item = catalog.item_by_id(args[1] if name == "put" else args[0])
        key, slot = item["id"], item["slot"]
        free = {"telegram_id": uid, "v2.items": key, f"v2.gear.{slot}": {"$ne": key},
                "v2.bound": {"$ne": key}}
        note = ""
        if name in ("eq", "un") and v2.get("battle"):
            note = "وسط نبرد نمی‌شه تجهیزات عوض کرد."
        elif name == "eq":
            if p.get("level", 1) < gear.need_level(item):
                note = "لولت کافی نیست."
            else:
                await self.players.update_one(
                    {"telegram_id": uid, "v2.items": key}, {"$set": {f"v2.gear.{slot}": key}})
                note = "✅ پوشیدی."
        elif name == "un":
            await self.players.update_one(
                {"telegram_id": uid, f"v2.gear.{slot}": key},
                {"$unset": {f"v2.gear.{slot}": ""}})
        elif name == "sell":
            sold = await self.players.update_one(
                free, {"$pull": {"v2.items": key}, "$inc": {"gold": gear.sell_price(item)}})
            return ui.card("فروش", f"✅ +{gear.sell_price(item)} سکه" if sold.modified_count
                           else "این آیتم فروختنی نیست.", HOME)
        elif name == "list":
            base = gear.prices(item)
            gold = base.get("gold", gear.sell_price(item) * 4)
            rzn = base.get("rzn", 10)
            rows = [[(f"{gold * m // 100} 💰", f"hub:put:gold:{key}:{m}"),
                     (f"{rzn * m // 100} 💠", f"hub:put:rzn:{key}:{m}")]
                    for m in (50, 100, 200)]
            return ui.card("قیمت آگهی", f"{short(item)}\nکارمزد فروش: {FEE}٪", *rows, HOME)
        elif name == "put":
            cur, mult = args[0], int(args[2])
            base = gear.prices(item)
            price = (base.get("gold", gear.sell_price(item) * 4) if cur == "gold"
                     else base.get("rzn", 10)) * mult // 100
            pulled = await self.players.update_one(free, {"$pull": {"v2.items": key}})
            if not pulled.modified_count:
                return ui.card("آگهی", "این آیتم قابل فروش نیست.", HOME)
            await self.listings.insert_one(
                {"_id": secrets.token_hex(6), "seller": uid, "item": key, "cur": cur,
                 "price": price, "state": "open", "at": time.time()})
            return ui.card("آگهی", "✅ آگهی ثبت شد.", [("📋 آگهی‌های من", "hub:mine")], HOME)
        p = await self.load(uid)
        v2 = p["v2"]
        body = (f"{note}\n" if note else "") + (
            f"{item['name_fa']}\nقدرت: +{gear.power(item)}٪ "
            f"{'حمله' if slot in gear.OFFENSE else 'دفاع (جمع دفاع‌ها نصف می‌شه)'}\n"
            f"لول لازم: {gear.need_level(item)}")
        rows = []
        if key in v2.get("items", []):
            worn = v2.get("gear", {}).get(slot) == key
            rows.append([("درآوردن", f"hub:un:{key}") if worn else ("✅ پوشیدن", f"hub:eq:{key}")])
            if not worn and key not in v2.get("bound", []):
                rows.append([(f"فروش {gear.sell_price(item)} 💰", f"hub:sell:{key}"),
                             ("📢 آگهی", f"hub:list:{key}")])
        else:
            rows = [[(f"خرید {price} {MONEY[cur][1]}", f"hub:buy:{cur}:{key}")]
                    for cur, price in gear.prices(item).items()]
        return ui.card("🔎 آیتم", body, *rows, HOME)

    async def buy(self, p: dict, cur: str, key: str):
        item = catalog.item_by_id(key)
        price = gear.prices(item).get(cur)
        if price is None or key in p["v2"].get("items", []):
            return ui.card("خرید", "این خرید ممکن نیست.", HOME)
        if cur == "stars":
            await self.invoice(p["telegram_id"], short(item), f"i:{key}", price)
            return ui.card("⭐ خرید", "فاکتور Stars فرستاده شد. آیتم استارزی قابل فروش نیست.",
                           HOME)
        field = MONEY[cur][0]
        got = await self.players.update_one(
            {"telegram_id": p["telegram_id"], field: {"$gte": price},
             "v2.items": {"$ne": key}} | FULL,
            {"$inc": {field: -price}, "$addToSet": {"v2.items": key}})
        if not got.modified_count:
            return ui.card("خرید", "موجودی کمه یا کوله پره.", HOME)
        return ui.card("✅ خریدی", short(item),
                       [("دیدن آیتم", f"hub:it:{key}")], HOME)

    async def trade(self, p: dict, name: str, args: list[str]):
        uid = p["telegram_id"]
        if name in ("p2p", "mine"):
            page = int(args[0]) if args else 0
            query = {"state": "open", "seller": uid if name == "mine" else {"$ne": uid}}
            total = await self.listings.count_documents(query)
            cursor = self.listings.find(query).sort("at", -1)
            if name == "p2p":
                cursor = cursor.skip(page * gear.PAGE).limit(gear.PAGE)
            found = await cursor.to_list(100)
            rows = [[(f"{short(catalog.item_by_id(x['item']))} • {x['price']}{MONEY[x['cur']][1]}",
                      f"hub:lot:{x['_id']}")] for x in found]
            nav = pager("hub:p2p", page, total) if name == "p2p" else []
            title = "📋 آگهی‌های من" if name == "mine" else "🤝 بازار بازیکن‌ها"
            return ui.card(title, f"{total} آگهی", *rows, nav, HOME)
        lot = await self.listings.find_one({"_id": args[0], "state": "open"})
        if not lot:
            return ui.card("آگهی", "این آگهی دیگه فعال نیست.", HOME)
        item, mine = catalog.item_by_id(lot["item"]), lot["seller"] == uid
        open_lot = {"_id": lot["_id"], "state": "open"}
        if name == "lot":
            button = (("✖️ لغو آگهی", f"hub:cancel:{lot['_id']}") if mine
                      else ("✅ خرید", f"hub:take:{lot['_id']}"))
            body = f"{item['name_fa']}\n+{gear.power(item)}٪\nقیمت: {lot['price']} "
            return ui.card("آگهی", body + MONEY[lot["cur"]][1], [button], HOME)
        if name == "cancel" and mine:
            if lot["item"] in p["v2"].get("items", []):
                return ui.card("آگهی", "همین آیتم رو داری؛ اول اون رو بفروش.", HOME)
            done = await self.listings.update_one(open_lot, {"$set": {"state": "cancelled"}})
            if done.modified_count:
                await self.players.update_one(
                    {"telegram_id": uid}, {"$addToSet": {"v2.items": lot["item"]}})
            return ui.card("آگهی", "لغو شد و آیتم برگشت.", HOME)
        if name != "take" or mine:
            return ui.card("آگهی", "این کار ممکن نیست.", HOME)
        claimed = await self.listings.update_one(open_lot, {"$set": {"state": "sold"}})
        if not claimed.modified_count:
            return ui.card("آگهی", "یکی زودتر خرید.", HOME)
        field, price = MONEY[lot["cur"]][0], lot["price"]
        paid = await self.players.update_one(
            {"telegram_id": uid, field: {"$gte": price},
             "v2.items": {"$ne": lot["item"]}} | FULL,
            {"$inc": {field: -price}, "$addToSet": {"v2.items": lot["item"]}})
        if not paid.modified_count:
            await self.listings.update_one({"_id": lot["_id"]}, {"$set": {"state": "open"}})
            return ui.card("خرید", "موجودی کمه، کوله پره یا این آیتم رو داری.", HOME)
        income = price * (100 - FEE) // 100
        await self.players.update_one({"telegram_id": lot["seller"]}, {"$inc": {field: income}})
        try:
            await self.send(lot["seller"], *ui.card(
                "💸 فروش", f"{short(item)}\n+{income} {MONEY[lot['cur']][1]}", ui.BACK))
        except Exception:
            logging.exception("could not notify seller")
        return ui.card("✅ خریدی", short(item), [("دیدن آیتم", f"hub:it:{item['id']}")], HOME)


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
    game = Market(database, admin, send, invoice)
    try:
        await database["players"].create_index([("telegram_id", ASCENDING)], unique=True)
        await database["players"].create_index([("name_normalized", ASCENDING)], unique=True)
        await database["listings"].create_index([("state", ASCENDING), ("at", ASCENDING)])
        await dispatcher_for(game, bot).start_polling(bot)
    finally:
        await bot.session.close()
        await client.close()
