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
