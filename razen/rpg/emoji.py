"""Premium (custom) emoji: admins teach the bot, every outgoing message uses them."""

import re

from aiogram.client.session.middlewares.base import BaseRequestMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import InlineKeyboardMarkup, MessageEntity

VS = "\ufe0f"


def units(text: str) -> int:
    """Telegram measures entity offsets in UTF-16 code units."""
    return len(text.encode("utf-16-le")) // 2


def extract(text: str, entities) -> dict[str, str]:
    """Map each premium emoji in a message to its plain fallback emoji."""
    raw, found = text.encode("utf-16-le"), {}
    for e in entities or ():
        if e.type == "custom_emoji":
            part = raw[e.offset * 2:(e.offset + e.length) * 2].decode("utf-16-le")
            found[part.replace(VS, "")] = e.custom_emoji_id
    return found


def compile_pattern(mapping: dict):
    if not mapping:
        return None
    parts = [f"{VS}?".join(map(re.escape, key)) + f"{VS}?"
             for key in sorted(mapping, key=len, reverse=True)]
    # Never cut a joined emoji (like a family) in the middle.
    return re.compile(f"(?<!\u200d)(?:{'|'.join(parts)})(?!{VS}?\u200d)")


class PremiumEmoji(BaseRequestMiddleware):
    def __init__(self, collection):
        self.collection = collection
        self.mapping: dict[str, str] = {}
        self.pattern = None

    def use(self, mapping: dict) -> None:
        self.mapping = dict(mapping)
        self.pattern = compile_pattern(self.mapping)

    async def load(self) -> None:
        row = await self.collection.find_one({"_id": "emoji"})
        self.use((row or {}).get("map", {}))

    async def save(self, mapping: dict) -> None:
        await self.collection.update_one(
            {"_id": "emoji"}, {"$set": {"map": mapping}}, upsert=True)
        self.use(mapping)

    async def command(self, text: str, entities) -> str:
        """Handle the admin's /emoji message and return the reply."""
        if text.split()[1:] == ["reset"]:
            await self.save({})
            return "♻️ همه‌ی ایموجی‌ها به حالت عادی برگشت."
        found = extract(text, entities)
        if not found:
            saved = " ".join(self.mapping) or "هیچی"
            return ("بعد از /emoji ایموجی‌های پرمیوم رو بفرست.\n"
                    "پاک کردن همه: /emoji reset\n\n"
                    f"ذخیره‌شده‌ها ({len(self.mapping)}): {saved}")
        await self.save(self.mapping | found)
        return f"✅ {len(found)} ایموجی ذخیره شد: {' '.join(found)}"

    def entities_for(self, text: str) -> list[MessageEntity]:
        return [MessageEntity(
            type="custom_emoji", offset=units(text[:m.start()]), length=units(m.group()),
            custom_emoji_id=self.mapping[m.group().replace(VS, "")])
            for m in self.pattern.finditer(text)]

    def button(self, button):
        """A leading emoji on a button becomes its premium icon."""
        match = self.pattern.match(button.text)
        rest = button.text[match.end():].strip() if match else ""
        if not rest:
            return button
        icon = self.mapping[match.group().replace(VS, "")]
        return button.model_copy(update={"text": rest, "icon_custom_emoji_id": icon})

    def decorate(self, method):
        if self.pattern is None:
            return method
        changes = {}
        # The bot sends plain text; messages with a parse mode are left alone.
        if not isinstance(getattr(method, "parse_mode", None), str):
            for field, extra in (("text", "entities"), ("caption", "caption_entities")):
                value = getattr(method, field, None)
                if isinstance(value, str) and hasattr(method, extra):
                    found = self.entities_for(value)
                    if found:
                        changes[extra] = list(getattr(method, extra) or []) + found
        keys = getattr(method, "reply_markup", None)
        if isinstance(keys, InlineKeyboardMarkup):
            rows = [[self.button(b) for b in row] for row in keys.inline_keyboard]
            if rows != keys.inline_keyboard:
                changes["reply_markup"] = InlineKeyboardMarkup(inline_keyboard=rows)
        return method.model_copy(update=changes) if changes else method

    async def __call__(self, make_request, bot, method):
        styled = self.decorate(method)
        if styled is method:
            return await make_request(bot, method)
        try:
            return await make_request(bot, styled)
        except TelegramBadRequest as error:
            if "not modified" in str(error):
                raise
            # A bad or forbidden emoji must never block the message itself.
            return await make_request(bot, method)
