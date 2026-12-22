"""Owner and admin panel. Every callback is checked server side."""

import asyncio
import logging
import re
import secrets
import time
from datetime import UTC, datetime

from razen.data import content_catalog as catalog
from razen.rpg import books, gear, ui

PLAYERS = {"level": {"$exists": True}}
READY = {"v2": {"$exists": True}}  # never create a half-built v2
FULL = {"v2.items.99": {"$exists": False}}
BACK = [("‹ مدیریت", "adm:home")]
PAGE = 8
CONFIRM_TTL = 600
STATS = {
    "gold": ("💰 سکه", "gold", 0, 10**12),
    "tokens": ("💠 توکن", "v2.tokens", 0, 10**12),
    "level": ("⭐ سطح", "level", 1, 1000),
    "xp": ("✨ XP", "experience", 0, 10**12),
    "energy": ("⚡ انرژی", "v2.energy", 0, gear.MAX_ENERGY),
    "mastery": ("📖 مستری", "v2.mastery", 0, 10**6),
}


def grid(buttons, width=2):
    return [buttons[i:i + width] for i in range(0, len(buttons), width)]


def nav(prefix, page, total):
    row = [("◀️", f"{prefix}:{page - 1}")] if page > 0 else []
    if (page + 1) * PAGE < total:
        row.append(("▶️", f"{prefix}:{page + 1}"))
    return row


def stamp(at):
    return datetime.fromtimestamp(at, UTC).strftime("%Y-%m-%d %H:%M") + " UTC"


def item_label(key):
    item = catalog.item_by_id(key)
    if not item:
        return key
    return f"{gear.SLOT_NAMES[item['slot']]} {catalog.RANKS_FA[item['rank_index']]} • {item['name_fa']}"


def book_label(key):
    book = books.BOOKS.get(key)
    return f"{book['icon']} {book['name']}" if book else "—"


def back_to(target):
    return [("‹ برگشت", f"adm:p:{target}")] if target else BACK


class Admin:
    def __init__(self, database, ids: set[int], send, owner: int | None = None):
        self.players = database["players"]
        self.settings = database["world_settings"]
        self.duels = database["duels"]
        self.payments = database["payments"]
        self.log = database["admin_log"]
        self.pending = database["admin_pending"]
        self.env = frozenset(ids)
        self.ids = ids
        self.send = send
        self._owner = owner
        self.loaded = False

    @property
    def owner(self) -> int:
        if self._owner is None:
            from razen.config import get_settings
            self._owner = int(get_settings().owner_id)
        return self._owner

    async def refresh(self) -> None:
        """Load admins added from the panel, once per process."""
        if not self.loaded:
            row = await self.settings.find_one({"_id": "admins"})
            self.ids.update((row or {}).get("ids", []))
            self.loaded = True

    async def maintenance(self) -> bool:
        row = await self.settings.find_one({"_id": "maintenance"})
        return bool(row and row.get("value"))

    async def record(self, actor, action, target=None, detail=""):
        await self.log.insert_one({"at": time.time(), "actor": actor, "action": action,
                                   "target": target, "detail": str(detail)[:200]})

    async def wait(self, uid: int, what: str | None) -> None:
        await self.players.update_one({"telegram_id": uid}, {"$set": {"v2.wait": what}})

    async def confirm(self, actor, action, args, question, target=0):
        token = secrets.token_hex(6)
        await self.pending.insert_one({"_id": token, "actor": actor, "action": action,
                                       "args": args, "state": "new", "at": time.time()})
        return ui.card("⚠️ تأیید", question, [("✅ تأیید", f"adm:ok:{token}")],
                       [("✖️ انصراف", f"adm:no:{token}")], back_to(target))

    # ---------- screens ----------

    async def panel(self, note: str = ""):
        total = await self.players.count_documents(PLAYERS)
        banned = await self.players.count_documents({"moderation.banned": True})
        on = await self.maintenance()
        body = (f"{note}\n\n" if note else "") + (
            f"👥 بازیکن‌ها: {total}\n⛔ بن‌شده: {banned}\n"
            f"🛠 تعمیرات: {'روشن' if on else 'خاموش'}")
        return ui.card(
            "👑 مدیریت", body,
            [("👥 بازیکن‌ها", "adm:list:0"), ("🔎 جستجو", "adm:find")],
            [("⛔ بن‌شده‌ها", "adm:bans:0"), ("📊 آمار", "adm:stats")],
            [("📣 اعلان همگانی", "adm:cast"), ("🎁 هدیه همگانی", "adm:mass")],
            [("🧾 لاگ", "adm:log:0"), ("👮 ادمین‌ها", "adm:admins")],
            [("🛠 خاموش کردن تعمیرات" if on else "🛠 روشن کردن تعمیرات",
              f"adm:maint:{int(not on)}")],
            ui.BACK)

    async def listing(self, query, page, prefix, title):
        total = await self.players.count_documents(query)
        cursor = self.players.find(query).sort("telegram_id", 1).skip(page * PAGE).limit(PAGE)
        rows = [[(f"{r.get('name', '—')} • {r['telegram_id']}", f"adm:p:{r['telegram_id']}")]
                for r in await cursor.to_list(PAGE)]
        return ui.card(title, f"{total} نفر • صفحه {page + 1}", *rows,
                       nav(prefix, page, total), BACK)

    async def player(self, target: int, note: str = ""):
        p = await self.players.find_one({"telegram_id": target})
        if p is None:
            return ui.card("🔎 بازیکن", "پیدا نشد.", BACK)
        from razen.rpg.world import SQUADS
        v2, mod = p.get("v2", {}), p.get("moderation", {})
        banned = mod.get("banned", False)
        book = v2.get("book")
        energy = gear.energy(v2, time.time())[0]
        status = "✅ فعال"
        if banned:
            until = stamp(mod["until"]) if mod.get("until") else "دائمی"
            status = f"⛔ بن تا {until}\nدلیل: {mod.get('reason') or '—'}"
        body = (f"{note}\n\n" if note else "") + (
            f"{p.get('name', '—')}  •  {target}\n"
            f"سطح {p.get('level', '—')}  •  XP {p.get('experience', 0)}\n"
            f"💰 {p.get('gold', 0)}  💠 {v2.get('tokens', 0)}  ⚡ {energy}\n"
            f"جوخه: {SQUADS.get(v2.get('squad'), ('—',))[0]}\n"
            f"گریمور: {book_label(book)}  •  مستری {v2.get('mastery', {}).get(book, 0)}\n"
            f"کتاب‌ها: {len(v2.get('owned', []))}  •  آیتم‌ها: {len(v2.get('items', []))}\n"
            f"نبرد: {'باز' if v2.get('battle') else '—'}  •  "
            f"دوئل: {'باز' if v2.get('duel') else '—'}  •  "
            f"ثبت‌نام: {'ناتمام' if v2.get('reg') else 'کامل'}\n"
            f"وضعیت: {status}")
        rows = [[("✅ رفع بن", f"adm:unban:{target}") if banned
                 else ("⛔ بن", f"adm:ban:{target}"), ("✉️ پیام", f"adm:dm:{target}")]]
        if "level" in p:
            rows += [
                [("🎁 دادن آیتم", f"adm:ig:{target}"), ("🗑 گرفتن آیتم", f"adm:it:{target}:0")],
                [("📚 گریمورها", f"adm:bk:{target}"), ("🏰 جوخه", f"adm:sq:{target}")]]
            rows += grid([(name, f"adm:sv:{target}:{key}")
                          for key, (name, *_) in STATS.items()], 3)
        rows.append([("♻️ ریست ثبت‌نام", f"adm:rr:{target}")])
        rows.append([("⚔️ ریست نبرد", f"adm:rb:{target}"), ("🤺 ریست دوئل", f"adm:rd:{target}")])
        return ui.card("🔎 بازیکن", body, *rows, BACK)

    async def item_menu(self, target, args):
        head = f"adm:ig:{target}"
        if not args:
            rows = grid([(t, f"{head}:{i}") for i, t in enumerate(catalog.SLOTS_FA)])
            return ui.card("🎁 اسلات", "آیتم هدیه قابل فروش نیست.", *rows, back_to(target))
        if len(args) == 1:
            rows = grid([(t, f"{head}:{args[0]}:{r}:0") for r, t in enumerate(catalog.RANKS_FA)])
            return ui.card("🎁 رده", catalog.SLOTS_FA[int(args[0])], *rows, [("‹ اسلات‌ها", head)])
        slot, rank, page = map(int, args)
        keys = [gear.item_id(slot, rank, n)
                for n in range(page * PAGE, min(200, (page + 1) * PAGE))]
        rows = [[(item_label(k), f"adm:igv:{target}:{k}")] for k in keys]
        return ui.card("🎁 آیتم", f"صفحه {page + 1}", *rows,
                       nav(f"{head}:{slot}:{rank}", page, 200),
                       [("‹ رده‌ها", f"{head}:{slot}")])

    async def owned_items(self, target, page, note=""):
        p = await self.players.find_one({"telegram_id": target}) or {}
        items = sorted(p.get("v2", {}).get("items", []), key=lambda k: int(k.split("_")[1]))
        rows = [[(item_label(k), f"adm:itx:{target}:{k}")]
                for k in items[page * PAGE:(page + 1) * PAGE]]
        return ui.card("🗑 گرفتن آیتم", f"{note}\n{len(items)} آیتم. برای حذف بزن.", *rows,
                       nav(f"adm:it:{target}", page, len(items)), back_to(target))

    def book_menu(self, target):
        rows = [[(books.TIERS[t][0], f"adm:bt:{target}:{t}:0")] for t in books.TIERS]
        return ui.card("📚 رده‌ی گریمور", "رده رو انتخاب کن یا اسم رو جستجو کن.", *rows,
                       [("🔎 جستجوی اسم", f"adm:bs:{target}")], back_to(target))

    async def book_view(self, target, key, note=""):
        book = books.BOOKS[key]
        body = f"{note}\n{book_label(key)}\n{books.TIERS[book['tier']][0]}"
        if not target:
            rows = [[("🎁 هدیه به همه", f"adm:bg:0:{key}")]]
        else:
            p = await self.players.find_one({"telegram_id": target}) or {}
            owned = key in p.get("v2", {}).get("owned", [])
            body += "\nداره ✅" if owned else "\nنداره"
            rows = ([[("⚡ فعال کن", f"adm:ba:{target}:{key}"),
                      ("🗑 بگیر", f"adm:bx:{target}:{key}")]] if owned
                    else [[("🎁 بده", f"adm:bg:{target}:{key}")]])
        return ui.card("📖 گریمور", body, *rows, [("‹ رده‌ها", f"adm:bk:{target}")])

    async def stats(self):
        now = time.time()
        total = await self.players.count_documents({})
        done = await self.players.count_documents(PLAYERS)
        day = await self.players.count_documents({"v2.last_seen": {"$gte": now - 86400}})
        week = await self.players.count_documents({"v2.last_seen": {"$gte": now - 7 * 86400}})
        paid = stars = refunded = 0
        async for row in self.payments.find({}):
            if row.get("refunded"):
                refunded += 1
            else:
                paid += 1
                stars += row.get("stars", 0)
        tiers = dict.fromkeys(books.TIERS, 0)
        async for row in self.players.find(PLAYERS, {"v2.owned": 1}):
            for key in row.get("v2", {}).get("owned", []):
                if key in books.BOOKS:
                    tiers[books.BOOKS[key]["tier"]] += 1
        body = (f"کل: {total}  •  ثبت‌نام‌شده: {done}\n"
                f"فعال ۲۴ ساعت: {day}  •  ۷ روز: {week}\n"
                f"⭐ پرداخت‌ها: {paid} ({stars} استارز)  •  برگشتی: {refunded}\n\n"
                "کتاب‌های دست بازیکن‌ها:\n"
                + "\n".join(f"{books.TIERS[t][0]}: {n}" for t, n in tiers.items()))
        return ui.card("📊 آمار", body, BACK)

    async def log_page(self, page):
        total = await self.log.count_documents({})
        cursor = self.log.find({}).sort("at", -1).skip(page * PAGE).limit(PAGE)
        lines = [f"{stamp(r['at'])}\n{r['actor']} • {r['action']} • {r.get('target') or '—'} "
                 f"{r.get('detail', '')[:80]}" for r in await cursor.to_list(PAGE)]
        return ui.card("🧾 لاگ", "\n\n".join(lines) or "خالی",
                       nav("adm:log", page, total), BACK)

    def admins(self, actor, note=""):
        if actor != self.owner:
            return ui.card("👮 ادمین‌ها", "فقط owner.", BACK)
        extra = sorted(self.ids - self.env - {self.owner})
        rows = [[(f"🗑 {i}", f"adm:ad:{i}")] for i in extra[:90]]
        body = f"{note}\nثابت (تنظیمات): {', '.join(map(str, sorted(self.env)))}"
        return ui.card("👮 ادمین‌ها", body, *rows, [("➕ افزودن", "adm:aa")], BACK)

    # ---------- typed input ----------

    async def text(self, p: dict, text: str):
        uid = p["telegram_id"]
        state = p["v2"].get("wait")
        if uid not in self.ids or not state:
            return await self.panel()
        used = await self.players.update_one(
            {"telegram_id": uid, "v2.wait": state}, {"$set": {"v2.wait": None}})
        if not used.modified_count:
            return await self.panel()
        kind, *args = state.split(":")
        value = text.strip()
        if kind == "find":
            if value.isdecimal():
                return await self.player(int(value))
            query = {"name_normalized": {"$regex": re.escape(value.casefold())}} | PLAYERS
            found = await self.players.find(query).limit(PAGE).to_list(PAGE)
            rows = [[(f"{r.get('name')} • {r['telegram_id']}", f"adm:p:{r['telegram_id']}")]
                    for r in found]
            return ui.card("🔎 نتیجه", f"{len(found)} مورد (حداکثر {PAGE})", *rows, BACK)
        if kind == "bs":
            found = [k for k, b in books.BOOKS.items() if value in b["name"] or value == k]
            rows = [[(book_label(k), f"adm:bv:{args[0]}:{k}")] for k in found[:20]]
            return ui.card("🔎 گریمور", f"{len(found)} مورد", *rows,
                           [("‹ رده‌ها", f"adm:bk:{args[0]}")])
        if kind == "cast":
            draft = text[:3000]
            return await self.confirm(uid, "cast", [draft], f"ارسال به همه؟\n\n{draft}")
        if kind == "dm":
            target, draft = int(args[0]), text[:3000]
            return await self.confirm(uid, "dm", [target, draft],
                                      f"ارسال به {target}؟\n\n{draft}", target)
        if kind == "reason":
            target, hours = map(int, args)
            reason = "" if value == "-" else value[:200]
            length = f"{hours} ساعت" if hours else "دائمی"
            return await self.confirm(uid, "ban", [target, hours, reason],
                                      f"بن {target} ({length})؟\nدلیل: {reason or '—'}", target)
        try:
            number = int(value)
        except ValueError:
            return ui.card("عدد نامعتبر", "فقط عدد بفرست.", BACK)
        if kind == "gold":
            if not 0 < number <= 10**6:
                return ui.card("عدد نامعتبر", "بین ۱ تا ۱۰۰۰۰۰۰.", BACK)
            return await self.confirm(uid, "massgold", [number], f"{number} سکه به همه؟")
        if kind == "aa":
            if uid != self.owner or number <= 0:
                return await self.panel()
            await self.settings.update_one(
                {"_id": "admins"}, {"$addToSet": {"ids": number}}, upsert=True)
            self.ids.add(number)
            await self.record(uid, "admin_add", number)
            return self.admins(uid, "✅ اضافه شد.")
        if kind == "sv":
            return await self.set_stat(uid, int(args[0]), args[1], value, number)
        return await self.panel()

    async def set_stat(self, actor, target, key, raw, number):
        name, field, low, high = STATS[key]
        p = await self.players.find_one({"telegram_id": target} | PLAYERS | READY)
        if not p:
            return await self.player(target)
        guard = {"telegram_id": target}
        if key == "mastery":
            book = p["v2"].get("book")
            if not book:
                return await self.player(target, "گریمور فعال نداره.")
            field = f"v2.mastery.{book}"
            old = p["v2"].get("mastery", {}).get(book)
        elif key == "energy":
            old = p["v2"].get("energy")
        elif field.startswith("v2."):
            old = p["v2"].get(field[3:])
        else:
            old = p.get(field)
        current = gear.energy(p["v2"], time.time())[0] if key == "energy" else (old or 0)
        # A leading sign changes the value, a plain number replaces it.
        new = current + number if raw.startswith(("+", "-")) else number
        new = max(low, min(high, new))
        change = {field: new}
        if key == "energy":
            change["v2.energy_at"] = time.time()
        done = await self.players.update_one(guard | {field: old}, {"$set": change})
        if not done.matched_count:
            return await self.player(target, "مقدار همین الان عوض شد؛ دوباره بزن.")
        await self.record(actor, f"set_{key}", target, f"{current} → {new}")
        return await self.player(target, f"✅ {name}: {new}")

    # ---------- buttons ----------

    async def button(self, p: dict, data: str):
        uid = p["telegram_id"]
        if uid not in self.ids:
            return ui.card("⛔", "دسترسی نداری.", ui.BACK)
        _, action, *args = data.split(":")
        await self.wait(uid, None)
        if action == "ok":
            return await self.execute(uid, args[0])
        if action == "no":
            await self.pending.delete_one({"_id": args[0], "actor": uid})
            return await self.panel("لغو شد.")
        if action in ("find", "cast"):
            await self.wait(uid, action)
            prompt = "آیدی یا اسم رو بفرست." if action == "find" else "متن پیام رو بفرست."
            return ui.card("✍️", prompt, BACK)
        if action == "list":
            return await self.listing(PLAYERS, int(args[0]), "adm:list", "👥 بازیکن‌ها")
        if action == "bans":
            return await self.listing(
                {"moderation.banned": True}, int(args[0]), "adm:bans", "⛔ بن‌شده‌ها")
        if action == "stats":
            return await self.stats()
        if action == "log":
            return await self.log_page(int(args[0]))
        if action == "maint":
            await self.settings.update_one(
                {"_id": "maintenance"}, {"$set": {"value": args[0] == "1"}}, upsert=True)
            await self.record(uid, "maintenance", detail=args[0])
            return await self.panel()
        if action == "mass":
            await self.wait(uid, None)
            return ui.card("🎁 هدیه همگانی", "به همه‌ی بازیکن‌های بن‌نشده.",
                           [("💰 سکه", "adm:mg"), ("🎒 آیتم", "adm:ig:0"),
                            ("📚 کتاب", "adm:bk:0")], BACK)
        if action == "mg":
            await self.wait(uid, "gold")
            return ui.card("💰", "تعداد سکه رو بفرست.", BACK)
        if action == "admins":
            return self.admins(uid)
        if action in ("aa", "ad"):
            if uid != self.owner:
                return self.admins(uid)
            if action == "aa":
                await self.wait(uid, "aa")
                return ui.card("➕", "آیدی عددی ادمین جدید رو بفرست.", BACK)
            return await self.confirm(uid, "deladmin", [int(args[0])], f"حذف ادمین {args[0]}؟")
        target, rest = int(args[0]), args[1:]
        if action == "p":
            return await self.player(target)
        if action == "dm":
            await self.wait(uid, f"dm:{target}")
            return ui.card("✉️", "متن پیام رو بفرست.", back_to(target))
        if action == "ban":
            if target in self.ids:
                return await self.player(target, "ادمین رو نمی‌شه بن کرد.")
            times = (("۱ ساعت", 1), ("۱ روز", 24), ("۷ روز", 168), ("۳۰ روز", 720),
                     ("دائمی", 0))
            rows = grid([(t, f"adm:bd:{target}:{h}") for t, h in times])
            return ui.card("⛔ مدت بن", str(target), *rows, back_to(target))
        if action == "bd":
            await self.wait(uid, f"reason:{target}:{int(rest[0])}")
            return ui.card("✍️ دلیل", "دلیل بن رو بفرست (یا - برای بدون دلیل).",
                           back_to(target))
        if action == "unban":
            await self.players.update_one({"telegram_id": target}, {
                "$set": {"moderation.banned": False},
                "$unset": {"moderation.until": "", "moderation.reason": ""}})
            await self.record(uid, "unban", target)
            return await self.player(target, "✅ رفع بن شد.")
        if action in ("rr", "rb", "rd"):
            what = {"rr": "ثبت‌نام", "rb": "نبرد", "rd": "دوئل"}[action]
            return await self.confirm(uid, action, [target], f"ریست {what} {target}؟", target)
        if action == "ig":
            return await self.item_menu(target, rest)
        if action == "igv":
            if not catalog.item_by_id(rest[0]):
                return await self.panel()
            if not target:
                return await self.confirm(uid, "massitem", [rest[0]],
                                          f"{item_label(rest[0])}\nبه همه؟")
            done = await self.players.update_one(
                {"telegram_id": target, "v2.items": {"$ne": rest[0]}} | PLAYERS | READY | FULL,
                {"$addToSet": {"v2.items": rest[0], "v2.bound": rest[0]}})
            if not done.modified_count:
                return await self.player(target, "این آیتم رو داره یا کوله پره.")
            await self.record(uid, "give_item", target, rest[0])
            return await self.player(target, f"✅ داده شد: {item_label(rest[0])}")
        if action == "it":
            return await self.owned_items(target, int(rest[0]))
        if action == "itx":
            return await self.take_item(uid, target, rest[0])
        if action == "bk":
            return self.book_menu(target)
        if action == "bs":
            await self.wait(uid, f"bs:{target}")
            return ui.card("🔎", "بخشی از اسم گریمور رو بفرست.", back_to(target))
        if action == "bt":
            tier, page = rest[0], int(rest[1])
            keys = sorted((k for k, b in books.BOOKS.items() if b["tier"] == tier),
                          key=lambda k: books.BOOKS[k]["name"])
            rows = [[(book_label(k), f"adm:bv:{target}:{k}")]
                    for k in keys[page * PAGE:(page + 1) * PAGE]]
            return ui.card(books.TIERS[tier][0], f"{len(keys)} کتاب • صفحه {page + 1}", *rows,
                           nav(f"adm:bt:{target}:{tier}", page, len(keys)),
                           [("‹ رده‌ها", f"adm:bk:{target}")])
        if action in ("bv", "bg", "bx", "ba") and rest and rest[0] in books.BOOKS:
            if action == "bv":
                return await self.book_view(target, rest[0])
            if action == "bg" and not target:
                return await self.confirm(uid, "massbook", [rest[0]],
                                          f"{book_label(rest[0])}\nبه همه؟")
            return await self.change_book(uid, target, action, rest[0])
        if action == "sq":
            from razen.rpg.world import SQUADS
            rows = [[(title, f"adm:sqs:{target}:{k}")] for k, (title, _) in SQUADS.items()]
            return ui.card("🏰 جوخه", str(target), *rows, back_to(target))
        if action == "sqs":
            from razen.rpg.world import SQUADS
            if rest[0] in SQUADS:
                await self.players.update_one(
                    {"telegram_id": target} | READY, {"$set": {"v2.squad": rest[0]}})
                await self.record(uid, "squad", target, rest[0])
            return await self.player(target, "✅ انجام شد.")
        if action == "sv" and rest[0] in STATS:
            await self.wait(uid, f"sv:{target}:{rest[0]}")
            return ui.card(STATS[rest[0]][0],
                           "عدد جدید رو بفرست. با + یا - مقدار کم و زیاد می‌شه.",
                           back_to(target))
        return await self.panel()

    async def take_item(self, actor, target, key):
        item = catalog.item_by_id(key)
        if not item:
            return await self.panel()
        done = await self.players.update_one(
            {"telegram_id": target, "v2.items": key},
            {"$pull": {"v2.items": key, "v2.bound": key}})
        if done.modified_count:
            await self.players.update_one(
                {"telegram_id": target, f"v2.gear.{item['slot']}": key},
                {"$unset": {f"v2.gear.{item['slot']}": ""}})
            await self.record(actor, "take_item", target, key)
        return await self.owned_items(target, 0, "✅ گرفته شد." if done.modified_count else "")

    async def change_book(self, actor, target, action, key):
        p = await self.players.find_one({"telegram_id": target, "v2.book": {"$exists": True}})
        if not p:
            return await self.book_view(target, key, "این بازیکن هنوز گریمور نداره.")
        idle = {"telegram_id": target, "v2.battle": None, "v2.duel": None}
        v2 = p["v2"]
        if action == "bg":
            done = await self.players.update_one(
                {"telegram_id": target}, {"$addToSet": {"v2.owned": key}})
        elif action == "ba":
            done = await self.players.update_one(
                idle | {"v2.owned": key}, {"$set": {"v2.book": key}})
        else:
            left = [k for k in v2.get("owned", []) if k != key]
            if not left:
                return await self.book_view(target, key, "آخرین کتابشه؛ نمی‌شه گرفت.")
            change = {"v2.owned": left}
            guard = {"telegram_id": target, "v2.owned": v2.get("owned"), "v2.book": v2["book"]}
            if v2["book"] == key:
                change["v2.book"] = left[0]
                guard |= {"v2.battle": None, "v2.duel": None}
            done = await self.players.update_one(guard, {"$set": change})
        if not done.modified_count:
            return await self.book_view(target, key, "تغییری نشد (شاید وسط نبرده).")
        await self.record(actor, {"bg": "give_book", "bx": "take_book", "ba": "use_book"}[action],
                          target, key)
        return await self.book_view(target, key, "✅ انجام شد.")

    # ---------- confirmed actions ----------

    async def cancel_duel(self, target):
        p = await self.players.find_one({"telegram_id": target}) or {}
        duel = p.get("v2", {}).get("duel")
        if duel:
            await self.duels.update_one(
                {"_id": duel, "state": {"$in": ["wait", "play"]}}, {"$set": {"state": "cancel"}})
            await self.players.update_many({"v2.duel": duel}, {"$set": {"v2.duel": None}})

    async def deliver(self, query, text):
        sent = 0
        async for row in self.players.find(query, {"telegram_id": 1}):
            try:
                await self.send(row["telegram_id"], text)
                sent += 1
            except Exception:
                logging.exception("send failed for %s", row["telegram_id"])
            await asyncio.sleep(0.05)
        return sent

    async def execute(self, actor, token):
        """Claim the pending action first, so a double tap does nothing."""
        key = {"_id": token, "actor": actor, "state": "new",
               "at": {"$gte": time.time() - CONFIRM_TTL}}
        claimed = await self.pending.update_one(key, {"$set": {"state": "done"}})
        if not claimed.modified_count:
            return await self.panel("این تأیید منقضی شده یا قبلاً اجرا شده.")
        row = await self.pending.find_one({"_id": token})
        action, args = row["action"], row["args"]
        everyone = PLAYERS | READY | {"moderation.banned": {"$ne": True}}
        if action == "cast":
            await self.record(actor, "broadcast", detail=args[0])
            sent = await self.deliver(PLAYERS | {"moderation.banned": {"$ne": True}}, args[0])
            return await self.panel(f"📣 برای {sent} نفر ارسال شد.")
        if action in ("massgold", "massitem", "massbook"):
            value = args[0]
            if action == "massgold":
                query, change = everyone, {"$inc": {"gold": value}}
            elif action == "massitem":
                query = everyone | FULL | {"v2.items": {"$ne": value}}
                change = {"$addToSet": {"v2.items": value, "v2.bound": value}}
            else:
                query = everyone | {"v2.book": {"$exists": True}}
                change = {"$addToSet": {"v2.owned": value}}
            done = await self.players.update_many(query, change)
            await self.record(actor, action, detail=value)
            return await self.panel(f"🎁 به {done.modified_count} نفر رسید.")
        if action == "deladmin":
            target = args[0]
            if actor != self.owner or target in self.env or target == self.owner:
                return await self.panel("این ادمین قابل حذف نیست.")
            await self.settings.update_one({"_id": "admins"}, {"$pull": {"ids": target}})
            self.ids.discard(target)
            await self.record(actor, "admin_remove", target)
            return self.admins(actor, "✅ حذف شد.")
        target = args[0]
        if action == "dm":
            sent = await self.deliver({"telegram_id": target}, args[1])
            await self.record(actor, "dm", target, args[1])
            return await self.player(target, "✅ ارسال شد." if sent else "ارسال نشد.")
        if action == "ban":
            if target in self.ids:
                return await self.player(target, "ادمین رو نمی‌شه بن کرد.")
            hours, reason = args[1], args[2]
            until = time.time() + hours * 3600 if hours else None
            await self.players.update_one({"telegram_id": target}, {"$set": {
                "moderation.banned": True, "moderation.until": until,
                "moderation.reason": reason}})
        elif action == "rr":
            from razen.rpg import admission
            p = await self.players.find_one({"telegram_id": target} | READY)
            if p:
                await self.cancel_duel(target)
                # Progress stays: a returning player only repeats the ceremony.
                await self.players.update_one({"telegram_id": target}, {"$set": {
                    "v2.reg": admission.start("level" in p), "v2.exam_done": False,
                    "v2.battle": None, "v2.seen": True}})
        elif action == "rb":
            await self.players.update_one(
                {"telegram_id": target} | READY, {"$set": {"v2.battle": None}})
        elif action == "rd":
            await self.cancel_duel(target)
        else:
            return await self.panel()
        await self.record(actor, action, target, args[1:])
        return await self.player(target, "✅ انجام شد.")
