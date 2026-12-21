import pytest

from razen.services.grimoires import GrimoireService


class FakePlayers:
    def __init__(self, player):
        self.player = player
        self.saved = None

    async def get_by_telegram_id(self, telegram_id):
        return self.player

    async def set_grimoire_if_empty(self, telegram_id, grimoire):
        if self.player.get("grimoire") is not None:
            return False
        self.player["grimoire"] = grimoire
        self.saved = grimoire
        return True


@pytest.mark.asyncio
async def test_grimoire_is_awarded_once():
    repository = FakePlayers({"telegram_id": 7, "grimoire": None})
    service = GrimoireService(repository)

    status, award = await service.award_once(7)
    assert status == "awarded"
    assert award == repository.saved

    second_status, second_award = await service.award_once(7)
    assert second_status == "already_has_grimoire"
    assert second_award == award


@pytest.mark.asyncio
async def test_grimoire_requires_existing_character():
    service = GrimoireService(FakePlayers(None))
    status, award = await service.award_once(7)
    assert status == "no_character"
    assert award is None
