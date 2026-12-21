"""MongoDB repositories for players and resumable registration sessions."""

from datetime import UTC, datetime, timedelta

from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError


class PlayerRepository:
    def __init__(self, database):
        self.collection = database["players"]
        self.registrations = database["registration_sessions"]

    async def ensure_indexes(self) -> None:
        await self.collection.create_index([("telegram_id", ASCENDING)], unique=True)
        await self.collection.create_index([("name_normalized", ASCENDING)], unique=True)
        await self.registrations.create_index([("telegram_id", ASCENDING)], unique=True)
        await self.registrations.create_index("expires_at", expireAfterSeconds=0)

    async def get_by_telegram_id(self, telegram_id: int) -> dict | None:
        return await self.collection.find_one({"telegram_id": telegram_id})

    async def name_exists(self, normalized_name: str) -> bool:
        return await self.collection.find_one(
            {"name_normalized": normalized_name}, {"_id": 1}
        ) is not None

    async def begin_registration(self, telegram_id: int, locale: str) -> None:
        now = datetime.now(UTC)
        await self.registrations.update_one(
            {"telegram_id": telegram_id},
            {"$set": {
                "locale": locale,
                "step": "awaiting_name",
                "updated_at": now,
                "expires_at": now + timedelta(hours=1),
            }},
            upsert=True,
        )

    async def registration_pending(self, telegram_id: int) -> bool:
        session = await self.registrations.find_one({"telegram_id": telegram_id})
        return session is not None and session.get("step") == "awaiting_name"

    async def clear_registration(self, telegram_id: int) -> None:
        await self.registrations.delete_one({"telegram_id": telegram_id})

    async def create(self, telegram_id: int, name: str, normalized_name: str, locale: str) -> bool:
        now = datetime.now(UTC)
        document = {
            "telegram_id": telegram_id,
            "name": name,
            "name_normalized": normalized_name,
            "locale": locale,
            "level": 1,
            "experience": 0,
            "stats": {"hp": 100, "mana": 100, "strength": 10, "defense": 10, "speed": 10},
            "grimoire": None,\n            "gold": 100,\n            "energy": 100,
            "created_at": now,
            "updated_at": now,
            "schema_version": 1,
        }
        try:
            await self.collection.insert_one(document)
            return True
        except DuplicateKeyError:
            return False

    async def set_grimoire_if_empty(self, telegram_id: int, grimoire: dict) -> bool:
        now = datetime.now(UTC)
        result = await self.collection.update_one(
            {"telegram_id": telegram_id, "grimoire": None},
            {"$set": {"grimoire": grimoire, "updated_at": now}},
        )
        return result.modified_count == 1
