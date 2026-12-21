import pytest

from razen.services.operations import OperationsService


class FakeRepository:
    def __init__(self):
        self.audit = []

    async def player_ids(self):
        return [11, 12, 13]

    async def audit_action(self, telegram_id, action, outcome, metadata=None):
        self.audit.append((telegram_id, action, outcome, metadata or {}))


class FakeBot:
    def __init__(self):
        self.messages = []

    async def send_message(self, player_id, text):
        self.messages.append((player_id, text))


@pytest.mark.asyncio
async def test_admin_broadcast_is_allowlisted_and_audited():
    repository = FakeRepository()
    bot = FakeBot()
    service = OperationsService(repository, admin_ids={999}, bot=bot)

    result = await service.admin_broadcast(999, "World event begins now")

    assert result == "broadcast:3:3"
    assert len(bot.messages) == 3
    assert all(text == "World event begins now" for _, text in bot.messages)
    assert repository.audit[-1][1:3] == ("admin_broadcast", "success")


@pytest.mark.asyncio
async def test_non_admin_cannot_broadcast():
    repository = FakeRepository()
    bot = FakeBot()
    service = OperationsService(repository, admin_ids={999}, bot=bot)

    result = await service.admin_broadcast(11, "Unauthorized")

    assert result == "admin_denied"
    assert bot.messages == []
