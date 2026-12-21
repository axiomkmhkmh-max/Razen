"""Application services for seven advanced RAZEN systems."""

import asyncio
import logging
import re
from datetime import UTC, datetime, timedelta

from razen.data.content_catalog import MATERIALS, item_by_id
from razen.data.endgame import EQUIPMENT, WORLD_BOSSES, WORLD_EVENTS
from razen.domain.operations import cooldown_seconds, valid_equipment
from razen.repositories.operations import OperationsRepository


class OperationsService:
    def __init__(self, repository: OperationsRepository, admin_ids: set[int] | None = None,
                 bot=None, log_channel_id: int | None = None, owner_id: int = 8766176697):
        self.repo = repository
        self.admin_ids = admin_ids or set()
        self.bot = bot
        self.log_channel_id = log_channel_id
        self.owner_id = int(owner_id)

    async def _notify(self, action: str, outcome: str, details: str = "") -> None:
        if self.bot is None or self.log_channel_id is None:
            return
        message = f"RAZEN AUDIT | {action} | {outcome}"
        if details:
            message += f"\n{details}"
        try:
            await self.bot.send_message(self.log_channel_id, message)
        except Exception:
            logging.getLogger(__name__).exception("Could not deliver RAZEN audit notification")

    def is_root(self, telegram_id: int) -> bool:
        return telegram_id == self.owner_id

    def is_admin(self, telegram_id: int) -> bool:
        return self.is_root(telegram_id) or telegram_id in self.admin_ids

    async def _allowed(self, telegram_id: int, action: str) -> bool:
        allowed = await self.repo.claim_cooldown(
            telegram_id, action, datetime.now(UTC), cooldown_seconds(action)
        )
        outcome = "allowed" if allowed else "rate_limited"
        await self.repo.audit_action(telegram_id, action, outcome)
        await self._notify(action, outcome, f"player={telegram_id}")
        return allowed

    async def claim_action(self, telegram_id: int, action: str) -> bool:
        return await self._allowed(telegram_id, action)

    async def boss_status(self, boss_key: str = "demon_king") -> tuple[str, dict | None]:
        data = WORLD_BOSSES.get(boss_key)
        if data is None:
            return "unknown_boss", None
        cycle = datetime.now(UTC).strftime("%Y-%m-%d")
        return "ok", await self.repo.get_or_create_boss(boss_key, data, cycle)

    async def boss_attack(self, telegram_id: int, boss_key: str = "demon_king"
                          ) -> tuple[str, dict | None, int]:
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        if player is None:
            return "no_character", None, 0
        data = WORLD_BOSSES.get(boss_key)
        if data is None:
            return "unknown_boss", None, 0
        if int(player.get("level", 1)) < data["min_level"]:
            return "level_low", None, 0
        if not await self._allowed(telegram_id, "boss_attack"):
            return "cooldown", None, 0
        cycle = datetime.now(UTC).strftime("%Y-%m-%d")
        boss = await self.repo.get_or_create_boss(boss_key, data, cycle)
        damage = max(8, int(player.get("stats", {}).get("strength", 10)) * 2)
        updated = await self.repo.damage_boss(boss["_id"], telegram_id, damage)
        if updated is None:
            current = await self.repo.bosses.find_one({"_id": boss["_id"]})
            if current and current.get("status") == "defeated":
                await self.repo.distribute_boss_rewards(current["_id"], data["drop"])
                return "boss_defeated", current, 0
            return "boss_defeated", boss, 0
        await self.repo.audit_action(telegram_id, "boss_attack", "damage",
                                     {"boss": boss_key, "damage": damage})
        if player.get("squad"):
            await self.repo.add_squad_reputation(player["squad"], max(1, damage // 10))
        if updated["status"] == "defeated":
            await self.repo.distribute_boss_rewards(updated["_id"], data["drop"])
        return "boss_defeated" if updated["status"] == "defeated" else "boss_hit", updated, damage

    async def active_event(self) -> dict | None:
        return await self.repo.active_event(datetime.now(UTC))

    async def start_event(self, telegram_id: int, event_key: str) -> bool:
        if not self.is_admin(telegram_id) or event_key not in WORLD_EVENTS:
            await self.repo.audit_action(telegram_id, "start_event", "denied",
                                         {"event": event_key})
            return False
        data = WORLD_EVENTS[event_key]
        expires = datetime.now(UTC) + timedelta(hours=data["duration_hours"])
        await self.repo.start_event(event_key, data, expires)
        await self.repo.audit_action(telegram_id, "start_event", "success",
                                     {"event": event_key})
        await self._notify("start_event", "success", f"admin={telegram_id} event={event_key}")
        return True

    async def forge(self, telegram_id: int, item_key: str) -> str:
        player = await self.repo.players.find_one({"telegram_id": telegram_id})
        item = EQUIPMENT.get(item_key)
        generated_item = item_by_id(item_key) if item is None else None
        if player is None:
            return "no_character"
        if item is None and generated_item is None:
            return "unknown_equipment"
        if not await self._allowed(telegram_id, "forge"):
            return "cooldown"
        if generated_item is not None:
            if not await self.repo.forge_catalogue_item(
                telegram_id, item_key, generated_item["craft_cost"]
            ):
                return "materials_low"
            await self.repo.audit_action(telegram_id, "forge", "success", {"item": item_key})
            return "forged"
        inventory_doc = await self.repo.inventory.find_one({"telegram_id": telegram_id}) or {}
        inventory = inventory_doc.get("items", {})
        if not valid_equipment(item, inventory):
            return "materials_low"
        query = {"telegram_id": telegram_id}
        query.update({f"items.{key}": {"$gte": amount}
                      for key, amount in item["cost"].items()})
        increments = {f"items.{key}": -amount for key, amount in item["cost"].items()}
        increments[f"items.{item_key}"] = increments.get(f"items.{item_key}", 0) + 1
        consumed = await self.repo.inventory.update_one(query, {"$inc": increments})
        if consumed.modified_count != 1:
            return "materials_low"
        await self.repo.audit_action(telegram_id, "forge", "success", {"item": item_key})
        return "forged"

    async def equip(self, telegram_id: int, item_key: str) -> str:
        item = EQUIPMENT.get(item_key) or item_by_id(item_key)
        if item is None:
            return "unknown_equipment"
        if not await self.repo.equip_item(telegram_id, item_key, item["slot"]):
            return "item_missing"
        await self.repo.audit_action(telegram_id, "equip", "success", {"item": item_key})
        return "equipped"

    async def leaderboard(self) -> list[dict]:
        return await self.repo.leaderboard()

    async def squad_leaderboard(self) -> list[dict]:
        return await self.repo.squad_leaderboard()

    async def admin_world_status(self, telegram_id: int) -> tuple[bool, dict | None]:
        if not self.is_admin(telegram_id):
            await self.repo.audit_action(telegram_id, "admin_world_status", "denied")
            return False, None
        await self.repo.audit_action(telegram_id, "admin_world_status", "success")
        return True, {"event": await self.active_event(), "metrics": await self.repo.admin_metrics()}


    async def admin_set_level(self, actor_id: int, target_id: int, level: int) -> str:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "admin_set_level", "denied",
                                         {"target": target_id})
            return "admin_denied"
        if not 1 <= level <= 500:
            return "admin_invalid_amount"
        if not await self.repo.set_player_level(target_id, level):
            return "no_character"
        await self.repo.audit_action(actor_id, "admin_set_level", "success",
                                     {"target": target_id, "level": level})
        await self._notify("set_level", "success",
                           f"admin={actor_id} target={target_id} level={level}")
        return "admin_updated"

    async def admin_broadcast(self, actor_id: int, text: str) -> str:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "admin_broadcast", "denied")
            return "admin_denied"
        if self.bot is None or not text.strip() or len(text) > 3000:
            return "admin_invalid_amount"
        ids = await self.repo.player_ids()
        semaphore = asyncio.Semaphore(10)
        send_lock = asyncio.Lock()
        loop = asyncio.get_running_loop()
        next_send = [loop.time()]
        sent = 0

        async def deliver(player_id: int) -> None:
            nonlocal sent
            async with semaphore:
                async with send_lock:
                    delay = next_send[0] - loop.time()
                    if delay > 0:
                        await asyncio.sleep(delay)
                    next_send[0] = loop.time() + 0.05
                try:
                    await self.bot.send_message(player_id, text.strip())
                    sent += 1
                except Exception:
                    logging.getLogger(__name__).exception(
                        "RAZEN broadcast delivery failed for player %s", player_id
                    )

        await asyncio.gather(*(deliver(player_id) for player_id in ids))
        await self.repo.audit_action(actor_id, "admin_broadcast", "success",
                                     {"target_count": len(ids), "sent": sent})
        await self._notify("broadcast", "completed", f"admin={actor_id} sent={sent}/{len(ids)}")
        return f"broadcast:{sent}:{len(ids)}"

    async def set_maintenance(self, actor_id: int, enabled: bool) -> str:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "maintenance", "denied")
            return "admin_denied"
        await self.repo.set_world_setting("maintenance", bool(enabled))
        await self.repo.audit_action(actor_id, "maintenance", "enabled" if enabled else "disabled")
        await self._notify("maintenance", "enabled" if enabled else "disabled",
                           f"admin={actor_id}")
        return "admin_updated"

    async def maintenance_enabled(self) -> bool:
        return bool(await self.repo.get_world_setting("maintenance", False))

    async def player_is_banned(self, telegram_id: int) -> bool:
        if self.is_admin(telegram_id):
            return False
        player = await self.repo.players.find_one(
            {"telegram_id": telegram_id}, {"moderation.banned": 1}
        )
        return bool((player or {}).get("moderation", {}).get("banned", False))

    async def admin_ban_player(self, actor_id: int, target_id: int, banned: bool) -> str:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "admin_ban", "denied",
                                         {"target": target_id})
            return "admin_denied"
        result = await self.repo.players.update_one(
            {"telegram_id": target_id},
            {"$set": {"moderation.banned": banned,
                      "moderation.updated_at": datetime.now(UTC)}},
        )
        if result.matched_count != 1:
            return "no_character"
        await self.repo.audit_action(actor_id, "admin_ban", "success",
                                     {"target": target_id, "banned": banned})
        await self._notify("moderation", "success",
                           f"admin={actor_id} target={target_id} banned={banned}")
        return "admin_updated"

    async def admin_grant_gold(self, actor_id: int, target_id: int, amount: int) -> str:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "admin_grant_gold", "denied",
                                         {"target": target_id})
            return "admin_denied"
        if not 1 <= amount <= 10_000_000:
            return "admin_invalid_amount"
        result = await self.repo.players.update_one(
            {"telegram_id": target_id},
            {"$inc": {"gold": amount}, "$set": {"updated_at": datetime.now(UTC)}},
        )
        if result.matched_count != 1:
            return "no_character"
        await self.repo.audit_action(actor_id, "admin_grant_gold", "success",
                                     {"target": target_id, "amount": amount})
        await self._notify("grant_gold", "success",
                           f"admin={actor_id} target={target_id} amount={amount}")
        return "admin_updated"

    async def admin_grant_item(self, actor_id: int, target_id: int,
                               item_key: str, amount: int) -> str:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "admin_grant_item", "denied",
                                         {"target": target_id, "item": item_key})
            return "admin_denied"
        if not 1 <= amount <= 100_000 or (
            item_by_id(item_key) is None and item_key not in MATERIALS
        ):
            return "admin_invalid_amount"
        if await self.repo.players.find_one({"telegram_id": target_id}, {"_id": 1}) is None:
            return "no_character"
        await self.repo.inventory.update_one(
            {"telegram_id": target_id},
            {"$setOnInsert": {"created_at": datetime.now(UTC)},
             "$inc": {f"items.{item_key}": amount}},
            upsert=True,
        )
        await self.repo.audit_action(actor_id, "admin_grant_item", "success",
                                     {"target": target_id, "item": item_key, "amount": amount})
        await self._notify("grant_item", "success",
                           f"admin={actor_id} target={target_id} item={item_key} amount={amount}")
        return "admin_updated"


    async def admin_panel(self, actor_id: int) -> tuple[str, dict | None]:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "admin_panel", "denied")
            return "admin_denied", None
        metrics = await self.repo.admin_metrics()
        await self.repo.audit_action(actor_id, "admin_panel", "success")
        return "ok", {
            **metrics,
            "role": "ROOT" if self.is_root(actor_id) else "ADMIN",
            "owner_id": self.owner_id,
        }

    async def admin_grant_tokens(self, actor_id: int, target_id: int, amount: int) -> str:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "admin_grant_tokens", "denied",
                                         {"target": target_id})
            return "admin_denied"
        if not 1 <= amount <= 1_000_000:
            return "admin_invalid_amount"
        if not await self.repo.grant_tokens(target_id, amount):
            return "no_character"
        await self.repo.audit_action(actor_id, "admin_grant_tokens", "success",
                                     {"target": target_id, "amount": amount})
        await self._notify("grant_tokens", "success",
                           f"admin={actor_id} target={target_id} amount={amount}")
        return "admin_updated"

    async def admin_create_gift_code(self, actor_id: int, code: str, tokens: int,
                                     gold: int, max_uses: int, expires_hours: int = 0) -> str:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "admin_create_gift_code", "denied")
            return "admin_denied"
        normalized = code.strip().upper()
        if (not re.fullmatch(r"[A-Z0-9_-]{4,24}", normalized)
                or not 0 <= tokens <= 1_000_000
                or not 0 <= gold <= 10_000_000
                or tokens + gold <= 0
                or not 1 <= max_uses <= 100_000
                or not 0 <= expires_hours <= 8760):
            return "admin_invalid_amount"
        now = datetime.now(UTC)
        expires_at = now + timedelta(hours=expires_hours) if expires_hours else None
        created = await self.repo.create_gift_code({
            "code": normalized, "tokens": tokens, "gold": gold,
            "max_uses": max_uses, "uses": 0, "claimed_by": [],
            "active": True, "created_by": actor_id,
            "created_at": now, "expires_at": expires_at,
        })
        if not created:
            return "gift_code_exists"
        await self.repo.audit_action(actor_id, "admin_create_gift_code", "success",
                                     {"code": normalized, "tokens": tokens, "gold": gold,
                                      "max_uses": max_uses, "expires_at": expires_at})
        await self._notify("create_gift_code", "success",
                           f"admin={actor_id} code={normalized} max_uses={max_uses}")
        return "gift_code_created"

    async def redeem_gift_code(self, telegram_id: int, code: str) -> str:
        normalized = code.strip().upper()
        player = await self.repo.players.find_one({"telegram_id": telegram_id}, {"_id": 1})
        if player is None:
            return "no_character"
        gift = await self.repo.redeem_gift_code(normalized, telegram_id, datetime.now(UTC))
        if gift is None:
            return "gift_code_invalid"
        increments = {}
        if gift.get("tokens", 0):
            increments["tokens"] = int(gift["tokens"])
        if gift.get("gold", 0):
            increments["gold"] = int(gift["gold"])
        await self.repo.players.update_one(
            {"telegram_id": telegram_id},
            {"$inc": increments, "$set": {"updated_at": datetime.now(UTC)}},
        )
        await self.repo.audit_action(telegram_id, "redeem_gift_code", "success",
                                     {"code": normalized, "tokens": gift.get("tokens", 0),
                                      "gold": gift.get("gold", 0)})
        return "gift_code_redeemed"

    async def admin_search_items(self, actor_id: int, query: str, page: int = 1) -> tuple[str, list[dict]]:
        if not self.is_admin(actor_id):
            await self.repo.audit_action(actor_id, "admin_search_items", "denied")
            return "admin_denied", []
        term = query.strip().casefold()
        if not term or not 1 <= page <= 2000:
            return "admin_invalid_amount", []
        offset = (page - 1) * 10
        matches = []
        # Catalogue is deterministic; scan a bounded window around the requested page.
        start = 1 if term.isdigit() else max(1, offset + 1)
        end = min(20000, start + 5000)
        for index in range(start, end + 1):
            item = item_by_id(f"item_{index:04d}")
            if item and (term in item["id"].casefold()
                         or term in item["name_en"].casefold()
                         or term in item["name_fa"].casefold()
                         or term == item["rank"]):
                matches.append(item)
                if len(matches) >= 10:
                    break
        await self.repo.audit_action(actor_id, "admin_search_items", "success",
                                     {"query": term, "results": len(matches)})
        return "ok", matches

    async def announce_release(self, version: str) -> str:
        version = version.strip()
        if self.bot is None or not version:
            return "release_skipped"
        if await self.repo.get_release_version() == version:
            return "release_unchanged"
        player_ids = await self.repo.player_ids()
        if not player_ids:
            return "release_no_players"
        text = (
            "🍀 یک فصل تازه در جهان RAZEN آغاز شده!\\n"
            "قدرت‌ها و ماجراجویی‌های تازه در انتظارت هستند.\\n\\n"
            "برای ورود به نسخه جدید و تازه‌سازی ربات، یک‌بار /start را بزن.\\n"
            "نگران نباش؛ شخصیت و تمام پیشرفتت محفوظ است. ✨"
        )
        result = await self.admin_broadcast(self.owner_id, text)
        if not result.startswith("broadcast:"):
            return result
        _, sent_text, total_text = result.split(":")
        sent, total = int(sent_text), int(total_text)
        if sent != total or total != len(player_ids):
            await self.repo.audit_action(
                self.owner_id, "release_announcement", "partial",
                {"version": version, "result": result},
            )
            return f"release_partial:{sent}:{total}"
        if not await self.repo.claim_release_version(version):
            return "release_unchanged"
        await self.repo.audit_action(self.owner_id, "release_announcement", "success",
                                     {"version": version, "result": result})
        return result
