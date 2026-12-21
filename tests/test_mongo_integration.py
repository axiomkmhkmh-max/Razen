"""Opt-in real MongoDB integration tests (set RAZEN_TEST_MONGODB_URI)."""
import os
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from razen.services.coop_raids import CoopRaidService


@pytest.mark.asyncio
async def test_coop_raid_persistence_and_role_round():
    uri = os.getenv("RAZEN_TEST_MONGODB_URI")
    if not uri:
        pytest.skip("RAZEN_TEST_MONGODB_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5000)
    database = client[f"razen_test_{uuid4().hex}"]
    try:
        await database["players"].insert_many([
            {"telegram_id": 101, "level": 99},
            {"telegram_id": 102, "level": 99},
        ])
        service = CoopRaidService(database)
        await service.ensure_indexes()
        status, raid = await service.create(101, "boss_0001")
        assert status == "created"
        raid_id = str(raid["_id"])
        status, joined = await service.join(raid_id, 102, "healer")
        assert status == "joined"
        assert len(joined["members"]) == 2
        status, _pending = await service.act(raid_id, 101, "strike")
        assert status == "action_saved"
        status, resolved = await service.act(raid_id, 102, "heal")
        assert status == "round_resolved"
        assert resolved["round"] == 1
        assert resolved["boss_hp"] < raid["boss_hp"]
    finally:
        await client.drop_database(database.name)
        await client.close()
