"""Player registration and profile application service."""

import re
import unicodedata

from razen.interaction.router import normalize_phrase
from razen.repositories.players import PlayerRepository

REGIONS = {
    "clover": {"clover", "clover kingdom", "پادشاهی شبدر", "شبدر", "کلاور"},
    "heart": {"heart", "heart kingdom", "پادشاهی قلب", "قلب"},
    "diamond": {"diamond", "diamond kingdom", "پادشاهی الماس", "الماس"},
    "spade": {"spade", "spade kingdom", "پادشاهی خاج", "پیک"},
}
STYLES = {
    "aggressive": {"aggressive", "offensive", "تهاجمی", "مهاجم"},
    "defensive": {"defensive", "tank", "دفاعی", "مدافع"},
    "tactical": {"tactical", "support", "تاکتیکی", "حمایتی"},
}
BACK = {"back", "بازگشت", "قبلی"}
CANCEL = {"cancel", "cancel registration", "لغو", "لغو ثبت نام", "انصراف"}
CONFIRM = {"confirm", "تأیید", "تایید", "تأیید نهایی", "ساخت شخصیت"}


def normalize_name(name: str) -> str:
    return normalize_phrase(name)


class PlayerService:
    def __init__(self, players: PlayerRepository):
        self.players = players

    async def get(self, telegram_id: int) -> dict | None:
        return await self.players.get_by_telegram_id(telegram_id)

    async def begin_registration(self, telegram_id: int, locale: str) -> None:
        if not await self.get(telegram_id):
            await self.players.begin_registration(telegram_id, locale)

    async def registration_pending(self, telegram_id: int) -> bool:
        return await self.players.registration_pending(telegram_id)

    async def registration_state(self, telegram_id: int) -> dict | None:
        return await self.players.get_registration(telegram_id)

    async def submit_registration(self, telegram_id: int, value: str, locale: str) -> tuple[str, dict]:
        session = await self.players.get_registration(telegram_id)
        if not session:
            return "missing", {}
        phrase = normalize_phrase(value)
        step = session.get("step", "awaiting_region")
        # Migrate sessions created by the previous one-step signup flow.
        if step == "awaiting_name" and not session.get("region"):
            await self.players.update_registration(
                telegram_id, "awaiting_name", {"region": "clover", "combat_style": "tactical"}
            )
            session = await self.players.get_registration(telegram_id) or session

        if phrase in CANCEL:
            await self.players.clear_registration(telegram_id)
            return "cancelled", {}

        if phrase in BACK:
            previous = {
                "awaiting_style": ("awaiting_region", {"region": session.get("region")}),
                "awaiting_name": ("awaiting_style", {"region": session.get("region"), "combat_style": session.get("combat_style")}),
                "awaiting_confirm": ("awaiting_name", {"region": session.get("region"), "combat_style": session.get("combat_style")}),
            }.get(step)
            if previous:
                await self.players.update_registration(telegram_id, previous[0], previous[1])
                return "step", await self.players.get_registration(telegram_id)
            return "step", session

        if step == "awaiting_region":
            region = next((key for key, aliases in REGIONS.items() if phrase in {normalize_phrase(x) for x in aliases}), None)
            if not region:
                return "invalid_region", session
            await self.players.update_registration(telegram_id, "awaiting_style", {"region": region})
            return "step", await self.players.get_registration(telegram_id)

        if step == "awaiting_style":
            style = next((key for key, aliases in STYLES.items() if phrase in {normalize_phrase(x) for x in aliases}), None)
            if not style:
                return "invalid_style", session
            await self.players.update_registration(telegram_id, "awaiting_name", {"combat_style": style})
            return "step", await self.players.get_registration(telegram_id)

        if step == "awaiting_name":
            clean_name = unicodedata.normalize("NFKC", value).strip()
            if not 2 <= len(clean_name) <= 24 or not re.fullmatch(r"[\w\- آ-ی]+", clean_name, re.UNICODE):
                return "invalid_name", session
            normalized = normalize_name(clean_name)
            if await self.players.name_exists(normalized):
                return "taken", session
            await self.players.update_registration(telegram_id, "awaiting_confirm", {
                "name": clean_name, "name_normalized": normalized,
            })
            return "step", await self.players.get_registration(telegram_id)

        if step == "awaiting_confirm":
            if phrase not in CONFIRM:
                return "confirm_required", session
            created = await self.players.create(
                telegram_id, session["name"], session["name_normalized"], locale,
                region=session["region"], combat_style=session["combat_style"],
            )
            if not created:
                return "taken", session
            await self.players.clear_registration(telegram_id)
            return "created", {"name": session["name"], "region": session["region"],
                               "combat_style": session["combat_style"]}
        return "missing", {}
