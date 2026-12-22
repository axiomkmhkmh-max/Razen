import os
import time
import uuid

import pytest
import pytest_asyncio
from pymongo import AsyncMongoClient

from razen.rpg.admin import Admin
from razen.rpg.app import Game

URI = os.getenv("RAZEN_TEST_MONGODB_URI")
pytestmark = pytest.mark.skipif(not URI, reason="MongoDB is not configured")
OWNER, HELPER, USER = 1, 2, 100


@pytest_asyncio.fixture
async def world():
    client = AsyncMongoClient(URI)
    name = f"razen_admin_{uuid.uuid4().hex}"
    database = client[name]
    sent = []

    async def send(uid, text):
        sent.append((uid, text))

    admin = Admin(database, {OWNER}, send, owner=OWNER)
    for uid in (OWNER, USER):
        await database["players"].insert_one({
            "telegram_id": uid, "name": f"p{uid}", "name_normalized": f"p{uid}",
            "level": 3, "experience": 5, "gold": 10,
            "v2": {"element": "fire", "book": "fire", "owned": ["fire"], "battle": None}})
    yield admin, Game(database, admin), database
    await client.drop_database(name)
    await client.close()


async def press(game, uid, data):
    return await game.screen(uid, data)


def buttons(screen):
    return [b.callback_data for row in screen[1].inline_keyboard for b in row]


async def player(database, uid=USER):
    return await database["players"].find_one({"telegram_id": uid})


async def test_non_admin_is_refused(world):
    admin, game, database = world
    p = await game.load(USER)
    await admin.button(p, f"adm:igv:{USER}:item_0001")
    assert "items" not in (await player(database))["v2"]


async def test_gift_is_bound_and_can_be_taken_back(world):
    _, game, database = world
    await press(game, OWNER, f"adm:igv:{USER}:item_0001")
    v2 = (await player(database))["v2"]
    assert v2["items"] == v2["bound"] == ["item_0001"]
    await press(game, OWNER, f"adm:itx:{USER}:item_0001")
    v2 = (await player(database))["v2"]
    assert v2["items"] == v2["bound"] == []


async def test_mass_gold_applies_once(world):
    _, game, database = world
    await press(game, OWNER, "adm:mg")
    screen = await game.screen(OWNER, "home", "50")
    ok = next(d for d in buttons(screen) if d.startswith("adm:ok:"))
    await press(game, OWNER, ok)
    await press(game, OWNER, ok)
    assert (await player(database))["gold"] == 60


async def test_temporary_ban_expires(world):
    _, game, database = world
    await database["players"].update_one(
        {"telegram_id": USER},
        {"$set": {"moderation": {"banned": True, "until": time.time() - 1}}})
    await game.load(USER)
    assert (await player(database))["moderation"]["banned"] is False


async def test_typed_stat_change(world):
    _, game, database = world
    await press(game, OWNER, f"adm:sv:{USER}:gold")
    await game.screen(OWNER, "home", "+5")
    p = await player(database)
    assert (p["gold"], p["level"], p["experience"]) == (15, 3, 5)


async def test_only_owner_manages_admins(world):
    admin, game, _ = world
    admin.ids.add(HELPER)
    p = await game.load(HELPER)
    await admin.button(p, "adm:aa")
    assert (await player(world[2], HELPER))["v2"].get("wait") is None


async def test_reset_duel_frees_both_players(world):
    admin, game, database = world
    await database["duels"].insert_one({"_id": "d1", "state": "play"})
    await database["players"].update_many({}, {"$set": {"v2.duel": "d1"}})
    p = await game.load(OWNER)
    screen = await admin.button(p, f"adm:rd:{USER}")
    await admin.button(p, buttons(screen)[0])
    assert (await player(database))["v2"]["duel"] is None
    assert (await player(database, OWNER))["v2"]["duel"] is None


async def test_keyboards_fit_telegram_limits(world):
    _, game, _ = world
    big = 9_999_999_999
    for data in ("adm:home", "adm:list:0", "adm:ig:0:9:9:24", "adm:bt:0:n:0",
                 f"adm:ig:{big}:9:9:24", f"adm:p:{USER}", "adm:stats"):
        found = buttons(await press(game, OWNER, data))
        assert len(found) <= 100
        assert all(len(d.encode()) <= 64 for d in found)
