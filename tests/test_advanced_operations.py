import pytest

from razen.services.operations import OperationsService
from razen.services.world_economy import WorldEconomyService


class FakeOperationsRepository:
    def __init__(self):
        self.events = []
        self.audit = []

    async def start_event(self, event_id, event, expires_at):
        self.events.append((event_id, event, expires_at))

    async def audit_action(self, telegram_id, action, outcome, metadata=None):
        self.audit.append((telegram_id, action, outcome, metadata))


class FakeEventService:
    def __init__(self, event):
        self.event = event

    async def active_event(self):
        return self.event


@pytest.mark.asyncio
async def test_only_allowlisted_admin_can_start_world_event():
    repository = FakeOperationsRepository()
    service = OperationsService(repository, {42})

    assert await service.start_event(42, "mana_surge")
    assert len(repository.events) == 1
    assert not await service.start_event(99, "mana_surge")
    assert repository.audit[-1][2] == "denied"


@pytest.mark.asyncio
async def test_unknown_world_event_is_rejected():
    repository = FakeOperationsRepository()
    service = OperationsService(repository, {42})

    assert not await service.start_event(42, "not_an_event")
    assert repository.events == []


@pytest.mark.asyncio
async def test_active_event_bonus_is_selected_by_event_key():
    service = WorldEconomyService(
        repository=None,
        gameplay=None,
        operations=FakeEventService({
            "event_id": "dungeon_rush",
            "data": {"bonus_xp": 25},
        }),
    )

    assert await service._event_bonus("dungeon_rush") == 25
    assert await service._event_bonus("mana_surge") == 0


class FakePlayerCollection:
    def __init__(self):
        self.documents = {
            7: {"telegram_id": 7, "moderation": {"banned": True}},
            8: {"telegram_id": 8, "moderation": {"banned": False}},
        }

    async def find_one(self, query, projection=None):
        return self.documents.get(query["telegram_id"])

    async def update_one(self, query, update):
        class Result:
            matched_count = 1 if query["telegram_id"] in self.documents else 0
        target = self.documents.get(query["telegram_id"])
        if target:
            target.setdefault("moderation", {})["banned"] = update["$set"]["moderation.banned"]
        return Result()


@pytest.mark.asyncio
async def test_moderation_checks_ban_state_and_admin_bypass():
    repository = FakeOperationsRepository()
    repository.players = FakePlayerCollection()
    service = OperationsService(repository, {42})
    assert await service.player_is_banned(7)
    assert not await service.player_is_banned(8)
    assert not await service.player_is_banned(42)


@pytest.mark.asyncio
async def test_admin_moderation_is_allowlisted_and_audited():
    repository = FakeOperationsRepository()
    repository.players = FakePlayerCollection()
    service = OperationsService(repository, {42})
    assert await service.admin_ban_player(42, 8, True) == "admin_updated"
    assert await service.admin_ban_player(99, 7, False) == "admin_denied"
    assert repository.players.documents[8]["moderation"]["banned"] is True
    assert repository.audit[-1][2] == "denied"


@pytest.mark.asyncio
async def test_admin_grants_reject_unbounded_amounts():
    service = OperationsService(FakeOperationsRepository(), {42})
    assert await service.admin_grant_gold(42, 7, 0) == "admin_invalid_amount"
    assert await service.admin_grant_item(42, 7, "item_0001", 100_001) == "admin_invalid_amount"
