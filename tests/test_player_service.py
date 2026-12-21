import pytest

from razen.services.players import PlayerService, normalize_name


class FakePlayers:
    def __init__(self):
        self.created = []
        self.pending = {}
        self.names = set()

    async def get_by_telegram_id(self, telegram_id):
        return None

    async def begin_registration(self, telegram_id, locale):
        self.pending[telegram_id] = {"step": "awaiting_region", "locale": locale}

    async def registration_pending(self, telegram_id):
        return telegram_id in self.pending

    async def get_registration(self, telegram_id):
        return self.pending.get(telegram_id)

    async def update_registration(self, telegram_id, step, fields):
        self.pending[telegram_id].update(fields)
        self.pending[telegram_id]["step"] = step
        return True

    async def clear_registration(self, telegram_id):
        self.pending.pop(telegram_id, None)

    async def name_exists(self, normalized_name):
        return normalized_name in self.names

    async def create(self, telegram_id, name, normalized_name, locale, region="clover", combat_style="tactical"):
        if normalized_name in self.names:
            return False
        self.names.add(normalized_name)
        self.created.append((telegram_id, name, normalized_name, locale, region, combat_style))
        return True


def test_name_normalization_handles_persian_variants():
    assert normalize_name("علي") == "علی"
    assert normalize_name("  Shin  ") == "shin"


@pytest.mark.asyncio
async def test_registration_is_resumable_multi_step_and_persists_identity():
    repository = FakePlayers()
    service = PlayerService(repository)
    await service.begin_registration(123, "fa")
    assert await service.registration_pending(123)

    status, state = await service.submit_registration(123, "پادشاهی قلب", "fa")
    assert status == "step" and state["step"] == "awaiting_style"
    status, state = await service.submit_registration(123, "تاکتیکی", "fa")
    assert status == "step" and state["step"] == "awaiting_name"
    status, state = await service.submit_registration(123, "Shin", "fa")
    assert status == "step" and state["step"] == "awaiting_confirm"
    status, data = await service.submit_registration(123, "تأیید", "fa")

    assert status == "created"
    assert data == {"name": "Shin", "region": "heart", "combat_style": "tactical"}
    assert repository.created == [(123, "Shin", "shin", "fa", "heart", "tactical")]
    assert not await service.registration_pending(123)


@pytest.mark.asyncio
async def test_registration_back_cancel_and_duplicate_name():
    repository = FakePlayers()
    service = PlayerService(repository)
    await service.begin_registration(123, "en")
    await service.submit_registration(123, "clover kingdom", "en")
    status, state = await service.submit_registration(123, "back", "en")
    assert status == "step" and state["step"] == "awaiting_region"
    await service.submit_registration(123, "clover kingdom", "en")
    await service.submit_registration(123, "aggressive", "en")
    await service.submit_registration(123, "Asta", "en")
    await service.submit_registration(123, "confirm", "en")
    await service.begin_registration(124, "en")
    await service.submit_registration(124, "heart kingdom", "en")
    await service.submit_registration(124, "defensive", "en")
    status, _ = await service.submit_registration(124, "Asta", "en")
    assert status == "taken"
    status, _ = await service.submit_registration(124, "cancel registration", "en")
    assert status == "cancelled"


@pytest.mark.asyncio
async def test_registration_rejects_invalid_name():
    repository = FakePlayers()
    service = PlayerService(repository)
    await service.begin_registration(123, "fa")
    await service.submit_registration(123, "clover", "fa")
    await service.submit_registration(123, "tactical", "fa")
    status, _ = await service.submit_registration(123, "x", "fa")
    assert status == "invalid_name"
