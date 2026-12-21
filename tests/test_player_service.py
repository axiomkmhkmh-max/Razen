import pytest

from razen.services.players import PlayerService, normalize_name


class FakePlayers:
    def __init__(self):
        self.created = []
        self.pending = set()

    async def get_by_telegram_id(self, telegram_id):
        return None

    async def begin_registration(self, telegram_id, locale):
        self.pending.add(telegram_id)

    async def registration_pending(self, telegram_id):
        return telegram_id in self.pending

    async def clear_registration(self, telegram_id):
        self.pending.discard(telegram_id)

    async def create(self, telegram_id, name, normalized_name, locale):
        self.created.append((telegram_id, name, normalized_name, locale))
        return True


def test_name_normalization_handles_persian_variants():
    assert normalize_name("علي") == "علی"
    assert normalize_name("  Shin  ") == "shin"


@pytest.mark.asyncio
async def test_registration_creates_player_and_clears_pending_session():
    repository = FakePlayers()
    service = PlayerService(repository)
    await service.begin_registration(123, "fa")

    assert await service.registration_pending(123)
    result = await service.register_name(123, "Shin", "fa")

    assert result == "created"
    assert repository.created == [(123, "Shin", "shin", "fa")]
    assert not await service.registration_pending(123)


@pytest.mark.asyncio
async def test_registration_rejects_invalid_name():
    service = PlayerService(FakePlayers())
    assert await service.register_name(123, "x", "fa") == "invalid"
