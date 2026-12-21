"""MongoDB player repository."""

from datetime import datetime, timezone
from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError


class PlayerRepository:
    def __init__(self, database):
        self.collection = database["players"]

    async def ensure_indexes(self) -> None:
        await self.collection.create_index([("telegram_id", ASCENDING)], unique=True)
        await self.collection.create_index([("name_normalized", ASCENDING)], unique=True)

    async def get_by_telegram_id(self, telegram_id: int) -> dict | None:
        return await self.collection.find_one({"telegram_id": telegram_id})

    async def name_exists(self, normalized_name: str) -> bool:
        return await self.collection.find_one({"name_normalized": normalized_name}, {"_id": 1}) is not None

    async def create(self, telegram_id: int, name: str, normalized_name: str, locale: str) -> bool:
        now = datetime.now(timezone.utc)
        document = {
            "telegram_id": telegram_id,
            "name": name,
            "name_normalized": normalized_name,
            "locale": locale,
            "level": 1,
            "experience": 0,
            "grimoire": None,
            "created_at": now,
            "updated_at": now,
            "schema_version": 1,
        }
        try:
            await self.collection.insert_one(document)
            return True
        except DuplicateKeyError:
            return False
