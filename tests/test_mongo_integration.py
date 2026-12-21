"""Opt-in real MongoDB integration tests (set RAZEN_TEST_MONGODB_URI)."""
import asyncio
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



@pytest.mark.asyncio
async def test_coop_raid_concurrent_join_cap_and_actions():
    uri = os.getenv("RAZEN_TEST_MONGODB_URI")
    if not uri:
        pytest.skip("RAZEN_TEST_MONGODB_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5000)
    database = client[f"razen_stress_{uuid4().hex}"]
    try:
        await database["players"].insert_many(
            [{"telegram_id": player_id, "level": 99} for player_id in range(201, 207)]
        )
        service = CoopRaidService(database)
        await service.ensure_indexes()
        status, raid = await service.create(201, "boss_0001")
        assert status == "created"
        raid_id = str(raid["_id"])

        roles = ["healer", "striker", "support", "support", "tank"]
        join_results = await asyncio.gather(*(
            service.join(raid_id, player_id, role)
            for player_id, role in zip(range(202, 207), roles, strict=True)
        ))
        assert sum(status == "joined" for status, _ in join_results) == 4
        current = await database["coop_raids"].find_one({"_id": raid["_id"]})
        assert len(current["members"]) == 5

        actions = {
            int(player_id): ("guard" if role == "tank" else
                             "heal" if role == "healer" else
                             "strike" if role == "striker" else "mark")
            for player_id, role in current["members"].items()
        }
        await __import__("asyncio").gather(*(
            service.act(raid_id, player_id, action)
            for player_id, action in actions.items()
        ))
        after = await database["coop_raids"].find_one({"_id": raid["_id"]})
        assert after["round"] == 1
        assert after["boss_hp"] < raid["boss_hp"]
    finally:
        await client.drop_database(database.name)
        await client.close()
