import pytest

from razen.services.operations import OperationsService


class AdminRepository:
    def __init__(self):
        self.audit = []
        self.players = PlayerStore()
        self.version = None
        self.gift = None

    async def audit_action(self, actor, action, outcome, metadata=None):
        self.audit.append((actor, action, outcome, metadata or {}))

    async def admin_metrics(self):
        return {"players": 4, "active_bosses": 2, "active_events": 1, "audit_records": 8}

    async def grant_tokens(self, target, amount):
        if target != 10:
            return False
        self.players.tokens += amount
        return True

    async def create_gift_code(self, document):
        if self.gift:
            return False
        self.gift = document
        return True

    async def redeem_gift_code(self, code, telegram_id, now):
        if not self.gift or self.gift["code"] != code or telegram_id in self.gift["claimed_by"]:
            return None
        if self.gift["uses"] >= self.gift["max_uses"]:
            return None
        self.gift["uses"] += 1
        self.gift["claimed_by"].append(telegram_id)
        return self.gift.copy()

    async def player_ids(self):
        return [10, 11]

    async def get_release_version(self):
        return self.version

    async def claim_release_version(self, version):
        if self.version == version:
            return False
        self.version = version
        return True


class PlayerStore:
    def __init__(self):
        self.tokens = 0

    async def find_one(self, query, projection=None):
        return {"_id": 1} if query.get("telegram_id") in {10, 11} else None

    async def update_one(self, query, update):
        class Result:
            matched_count = 1
        return Result()


@pytest.mark.asyncio
async def test_root_owner_is_always_admin_and_panel_is_audited():
    repo = AdminRepository()
    service = OperationsService(repo, admin_ids=set(), owner_id=8766176697)
    status, panel = await service.admin_panel(8766176697)
    assert status == "ok"
    assert panel["role"] == "ROOT"
    assert panel["players"] == 4
    assert (8766176697, "admin_panel", "success", {}) in repo.audit


@pytest.mark.asyncio
async def test_admin_token_grant_is_owner_allowlisted_and_bounded():
    repo = AdminRepository()
    service = OperationsService(repo, admin_ids=set(), owner_id=8766176697)
    assert await service.admin_grant_tokens(123, 10, 5) == "admin_denied"
    assert await service.admin_grant_tokens(8766176697, 10, 5) == "admin_updated"
    assert await service.admin_grant_tokens(8766176697, 10, 0) == "admin_invalid_amount"


@pytest.mark.asyncio
async def test_gift_code_create_and_redeem_is_limited_and_audited():
    repo = AdminRepository()
    service = OperationsService(repo, admin_ids=set(), owner_id=8766176697)
    assert await service.admin_create_gift_code(8766176697, "RAZEN2026", 20, 100, 1) == "gift_code_created"
    assert await service.redeem_gift_code(10, "razen2026") == "gift_code_redeemed"
    assert await service.redeem_gift_code(10, "razen2026") == "gift_code_invalid"
    assert await service.redeem_gift_code(11, "razen2026") == "gift_code_invalid"


@pytest.mark.asyncio
async def test_release_announcement_runs_only_when_version_changes():
    class FakeBot:
        def __init__(self):
            self.messages = []
        async def send_message(self, player_id, text):
            self.messages.append((player_id, text))

    repo = AdminRepository()
    bot = FakeBot()
    service = OperationsService(repo, admin_ids=set(), bot=bot, owner_id=8766176697)
    assert (await service.announce_release("2.0.0")).startswith("broadcast:")
    assert len(bot.messages) == 2
    assert all("/start" in message for _, message in bot.messages)
    assert "\\n" not in bot.messages[0][1]
    assert "\n" in bot.messages[0][1]
    assert await service.announce_release("2.0.0") == "release_unchanged"
    assert len(bot.messages) == 2


@pytest.mark.asyncio
async def test_release_announcement_retries_after_partial_delivery():
    class FlakyBot:
        def __init__(self):
            self.messages = []
            self.failed_once = False

        async def send_message(self, player_id, text):
            if player_id == 11 and not self.failed_once:
                self.failed_once = True
                raise RuntimeError("temporary Telegram failure")
            self.messages.append((player_id, text))

    repo = AdminRepository()
    bot = FlakyBot()
    service = OperationsService(repo, admin_ids=set(), bot=bot, owner_id=8766176697)
    assert await service.announce_release("3.0.0") == "release_partial:1:2"
    assert repo.version is None
    assert (await service.announce_release("3.0.0")) == "broadcast:2:2"
    assert repo.version == "3.0.0"
    assert len(bot.messages) == 3
