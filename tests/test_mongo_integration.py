"""Opt-in real MongoDB integration tests (set RAZEN_TEST_MONGODB_URI)."""
import asyncio
import os
from uuid import uuid4

import pytest
from pymongo import AsyncMongoClient

from razen.repositories.operations import OperationsRepository
from razen.services.coop_dungeons import CoopDungeonService
from razen.services.coop_raids import CoopRaidService
from razen.services.dungeon_runs import DungeonRunService
from razen.services.operations import OperationsService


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
        await database["coop_raids"].update_one(
            {"_id": raid["_id"]}, {"$set": {"boss_hp": 1}}
        )
        status, joined = await service.join(raid_id, 102, "healer")
        assert status == "joined"
        assert len(joined["members"]) == 2
        status, _pending = await service.act(raid_id, 101, "strike")
        assert status == "action_saved"
        status, resolved = await service.act(raid_id, 102, "heal")
        assert status == "round_resolved"
        assert resolved["round"] == 1
        assert resolved["status"] == "cleared"
        assert resolved["boss_hp"] == 0
        rewarded = await database["players"].find_one({"telegram_id": 101})
        assert rewarded["gold"] == raid["boss"]["reward_gold"]
        assert rewarded["experience"] == raid["boss"]["reward_xp"]
        inventory = await database["player_inventory"].find_one({"telegram_id": 101})
        assert inventory["items"][raid["boss"]["drop_item"]] == 1
        await service.status(raid_id, 101)
        after_retry = await database["players"].find_one({"telegram_id": 101})
        assert after_retry["gold"] == rewarded["gold"]
        inventory_after_retry = await database["player_inventory"].find_one({"telegram_id": 101})
        assert inventory_after_retry["items"][raid["boss"]["drop_item"]] == 1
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
        await asyncio.gather(*(
            service.act(raid_id, player_id, action)
            for player_id, action in actions.items()
        ))
        after = await database["coop_raids"].find_one({"_id": raid["_id"]})
        assert after["round"] == 1
        assert after["boss_hp"] < raid["boss_hp"]
    finally:
        await client.drop_database(database.name)
        await client.close()


@pytest.mark.asyncio
async def test_branching_dungeon_choice_persists_route_effects():
    uri = os.getenv("RAZEN_TEST_MONGODB_URI")
    if not uri:
        pytest.skip("RAZEN_TEST_MONGODB_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5000)
    database = client[f"razen_branch_{uuid4().hex}"]
    try:
        await database["players"].insert_one({
            "telegram_id": 301, "level": 99, "energy": 100,
            "stats": {"hp": 100, "mana": 100, "strength": 20, "defense": 10},
            "equipment": {},
        })
        service = DungeonRunService(database)
        await service.ensure_indexes()
        status, run = await service.start(301, "dungeon_0008")
        assert status == "started"
        assert run["branch_node"] == "sealed_hall"
        status, chosen = await service.choose_path(301, "middle")
        assert status == "branch_chosen"
        assert chosen["branch_node"] == "sunken_archive"
        assert chosen["branch_modifier"] == "cache"
        assert chosen["player_mana"] == 100
        assert chosen["branch_reward_multiplier"] == 1.2
    finally:
        await client.drop_database(database.name)
        await client.close()

@pytest.mark.asyncio
async def test_admin_world_controls_persist_and_enforce_allowlist():
    uri = os.getenv("RAZEN_TEST_MONGODB_URI")
    if not uri:
        pytest.skip("RAZEN_TEST_MONGODB_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5000)
    database = client[f"razen_admin_{uuid4().hex}"]
    try:
        await database["players"].insert_one({"telegram_id": 401, "level": 2})
        repository = OperationsRepository(database)
        await repository.ensure_indexes()
        service = OperationsService(repository, admin_ids={999})
        assert await service.set_maintenance(999, True) == "admin_updated"
        assert await service.maintenance_enabled() is True
        assert await service.set_maintenance(401, False) == "admin_denied"
        assert await service.admin_set_level(999, 401, 75) == "admin_updated"
        player = await database["players"].find_one({"telegram_id": 401})
        assert player["level"] == 75
    finally:
        await client.drop_database(database.name)
        await client.close()



@pytest.mark.asyncio
async def test_coop_dungeon_stage_progression_and_reward_claim():
    uri = os.getenv("RAZEN_TEST_MONGODB_URI")
    if not uri:
        pytest.skip("RAZEN_TEST_MONGODB_URI is not configured")
    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5000)
    database = client[f"razen_coop_dungeon_{uuid4().hex}"]
    try:
        await database["players"].insert_many([
            {"telegram_id": 501, "level": 99, "energy": 100},
            {"telegram_id": 502, "level": 99, "energy": 100},
        ])
        service = CoopDungeonService(database)
        await service.ensure_indexes()
        status, run = await service.create(501, "dungeon_0008")
        assert status == "created"
        run_id = str(run["_id"])
        status, _joined = await service.join(run_id, 502, "healer")
        assert status == "joined"
        await database["coop_dungeon_runs"].update_one(
            {"_id": run["_id"]}, {"$set": {"stage_hp": 1}}
        )
        await service.act(run_id, 501, "strike")
        status, advanced = await service.act(run_id, 502, "heal")
        assert status == "round_resolved"
        assert advanced["stage"] == 2

        await database["coop_dungeon_runs"].update_one(
            {"_id": run["_id"]},
            {"$set": {"stage": run["stages"], "boss_phase": True, "boss_hp": 1}},
        )
        await service.act(run_id, 501, "strike")
        status, cleared = await service.act(run_id, 502, "heal")
        assert status == "round_resolved"
        assert cleared["status"] == "cleared"
        rewarded = await database["players"].find_one({"telegram_id": 501})
        assert rewarded["experience"] == run["dungeon"]["reward_xp"]
        inventory = await database["player_inventory"].find_one({"telegram_id": 501})
        assert inventory["items"][run["dungeon"]["reward_material"]] == run["dungeon"]["reward_quantity"]
        await service.status(run_id, 501)
        retry = await database["players"].find_one({"telegram_id": 501})
        assert retry["experience"] == rewarded["experience"]
        inventory_after_retry = await database["player_inventory"].find_one({"telegram_id": 501})
        assert inventory_after_retry["items"][run["dungeon"]["reward_material"]] == run["dungeon"]["reward_quantity"]
    finally:
        await client.drop_database(database.name)
        await client.close()


@pytest.mark.asyncio
async def test_grimoire_registration_persists_steps_and_creates_styled_player():
    uri = os.getenv("RAZEN_TEST_MONGODB_URI")
    if not uri:
        pytest.skip("RAZEN_TEST_MONGODB_URI is not configured")
    from razen.repositories.players import PlayerRepository
    from razen.services.players import PlayerService

    client = AsyncMongoClient(uri, serverSelectionTimeoutMS=5000)
    database = client[f"razen_registration_{uuid4().hex}"]
    try:
        repository = PlayerRepository(database)
        await repository.ensure_indexes()
        service = PlayerService(repository)
        await service.begin_registration(901, "fa")
        await service.submit_registration(901, "پادشاهی شبدر", "fa")

        # A fresh service instance simulates a bot process restart.
        resumed = PlayerService(PlayerRepository(database))
        status, state = await resumed.submit_registration(901, "تهاجمی", "fa")
        assert status == "step"
        assert state["step"] == "awaiting_name"
        await resumed.submit_registration(901, "AstaTest", "fa")
        status, _ = await resumed.submit_registration(901, "تأیید", "fa")
        assert status == "created"

        player = await database["players"].find_one({"telegram_id": 901})
        assert player["region"] == "clover"
        assert player["combat_style"] == "aggressive"
        assert player["stats"]["strength"] == 12
        assert player["stats"]["defense"] == 9
        assert await database["registration_sessions"].find_one({"telegram_id": 901}) is None
    finally:
        await client.drop_database(database.name)
        await client.close()
