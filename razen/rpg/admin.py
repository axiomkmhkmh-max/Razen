"""Owner and admin panel: metrics, maintenance, moderation and broadcast."""

import asyncio
import logging
import re

from razen.rpg import ui

PLAYERS = {"level": {"$exists": True}}
BACK = [("‹ مدیریت", "adm:home")]
PAGE = 8


def player_row(r):
    return [(f"{r.get('name') or 'ثبت‌نام ناتمام'} • {r['telegram_id']}",
             f"adm:p:{r['telegram_id']}")]


class Admin:
    def __init__(self, database, ids: set[int], send):
        self.players = database["players"]
        self.settings = database["world_settings"]
        self.ids = ids
        self.send = send

    async def maintenance(self) -> bool:
        row = await self.settings.find_one({"_id": "maintenance"})
        return bool(row and row.get("value"))

    async def panel(self, note: str = ""):
        everyone = await self.players.count_documents({})
        total = await self.players.count_documents(PLAYERS)
        banned = await self.players.count_documents({"moderation.banned": True})
        on = await self.maintenance()
        body = (f"{note}\n\n" if note else "") + (
            f"👥 بازیکن‌ها: {everyone} (ثبت‌نام کامل: {total})\n⛔ بن‌شده: {banned}\n"
            f"🛠 تعمیرات: {'روشن' if on else 'خاموش'}"
        )
        return ui.card(
            "👑 مدیریت", body,
            [("👥 لیست بازیکن‌ها", "adm:list:0")],
            [("🔎 پیدا کردن بازیکن", "adm:find")],
            [("📣 اعلان همگانی", "adm:cast")],
            [("🛠 خاموش کردن تعمیرات" if on else "🛠 روشن کردن تعمیرات",
              f"adm:maint:{int(not on)}")],
            ui.BACK,
        )

    async def listing(self, page: int):
        total = await self.players.count_documents({})
        cursor = self.players.find({}).sort("telegram_id", 1).skip(page * PAGE).limit(PAGE)
        rows = [player_row(r) for r in await cursor.to_list(PAGE)]
        arrows = [("◀️", f"adm:list:{page - 1}")] if page else []
        if (page + 1) * PAGE < total:
            arrows.append(("▶️", f"adm:list:{page + 1}"))
        if arrows:
            rows.append(arrows)
        return ui.card("👥 بازیکن‌ها", f"{total} نفر • صفحه {page + 1}", *rows, BACK)

    async def player(self, target: int, note: str = ""):
        p = await self.players.find_one({"telegram_id": target})
        if p is None:
            return ui.card("🔎 بازیکن", "پیدا نشد.", BACK)
        banned = p.get("moderation", {}).get("banned", False)
        body = (f"{note}\n\n" if note else "") + (
            f"{p.get('name') or 'ثبت‌نام ناتمام'}  •  {target}\n"
            f"سطح {p.get('level', '—')}  •  💰 {p.get('gold', 0)}\n"
            f"وضعیت: {'⛔ بن' if banned else '✅ فعال'}"
        )
        rows = [[("✅ رفع بن" if banned else "⛔ بن", f"adm:ban:{target}:{int(not banned)}")]]
        if "level" in p:
            rows.append([("+۱۰۰ سکه", f"adm:gold:{target}"), ("+۱ سطح", f"adm:level:{target}")])
        return ui.card("🔎 بازیکن", body, *rows, BACK)

    async def wait(self, uid: int, what: str | None) -> None:
        await self.players.update_one({"telegram_id": uid}, {"$set": {"v2.wait": what}})

    async def text(self, p: dict, text: str):
        uid = p["telegram_id"]
        if p["v2"].get("wait") == "find":
            await self.wait(uid, None)
            value = text.strip()
            if value.isdecimal():
                return await self.player(int(value))
            query = {"name": {"$regex": re.escape(value), "$options": "i"}}
            found = await self.players.find(query).limit(PAGE).to_list(PAGE)
            return ui.card("🔎 نتیجه", f"{len(found)} مورد", *[player_row(r) for r in found], BACK)
        await self.players.update_one(
            {"telegram_id": uid}, {"$set": {"v2.wait": None, "v2.draft": text[:3000]}})
        return ui.card("📣 پیش‌نمایش", text[:3000], [("✅ ارسال به همه", "adm:send")], BACK)

    async def button(self, p: dict, data: str):
        uid = p["telegram_id"]
        _, action, *args = data.split(":")
        await self.wait(uid, action if action in ("find", "cast") else None)
        if action == "list":
            return await self.listing(int(args[0]))
        if action == "p":
            return await self.player(int(args[0]))
        if action == "find":
            return ui.card("🔎 بازیکن", "آیدی عددی یا اسم بازیکن رو بفرست.", BACK)
        if action == "cast":
            return ui.card("📣 اعلان", "متن پیام رو بفرست.", BACK)
        if action == "maint":
            await self.settings.update_one(
                {"_id": "maintenance"}, {"$set": {"value": args[0] == "1"}}, upsert=True)
        if action in ("ban", "gold", "level"):
            target = int(args[0])
            change = {
                "ban": {"$set": {"moderation.banned": args[-1] == "1"}},
                "gold": {"$inc": {"gold": 100}},
                "level": {"$inc": {"level": 1}},
            }[action]
            query = {"telegram_id": target}
            if action != "ban":
                query |= PLAYERS
            await self.players.update_one(query, change)
            return await self.player(target, "✅ انجام شد.")
        if action == "send":
            draft = p["v2"].get("draft")
            claimed = await self.players.update_one(
                {"telegram_id": uid, "v2.draft": draft}, {"$set": {"v2.draft": None}})
            if not draft or not claimed.modified_count:
                return await self.panel()
            sent = 0
            query = PLAYERS | {"moderation.banned": {"$ne": True}}
            async for row in self.players.find(query, {"telegram_id": 1}):
                try:
                    await self.send(row["telegram_id"], draft)
                    sent += 1
                except Exception:
                    logging.exception("broadcast failed for %s", row["telegram_id"])
                await asyncio.sleep(0.05)
            return await self.panel(f"📣 برای {sent} نفر ارسال شد.")
        return await self.panel()
