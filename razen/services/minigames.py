"""Persistent daily mini-game service with idempotent reward claims."""
from datetime import UTC, datetime, timedelta

from pymongo import ASCENDING, ReturnDocument
from pymongo.errors import DuplicateKeyError

from razen.domain.minigames import daily_challenge


class MiniGameService:
    def __init__(self, database):
        self.sessions = database["minigame_sessions"]
        self.players = database["players"]

    async def ensure_indexes(self) -> None:
        await self.sessions.create_index(
            [("telegram_id", ASCENDING), ("day", ASCENDING)], unique=True
        )
        await self.sessions.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)

    async def start_daily(self, telegram_id: int) -> tuple[str, dict | None]:
        if await self.players.find_one({"telegram_id": telegram_id}, {"_id": 1}) is None:
            return "no_character", None
        today_date = datetime.now(UTC).date()
        today = today_date.isoformat()
        challenge = daily_challenge(telegram_id, today_date)
        now = datetime.now(UTC)
        expires = datetime.combine(today_date + timedelta(days=1), datetime.min.time(), UTC)
        try:
            await self.sessions.update_one(
                {"telegram_id": telegram_id, "day": today},
                {"$setOnInsert": {
                    "telegram_id": telegram_id, "day": today,
                    "challenge_id": challenge["challenge_id"], "kind": challenge["kind"],
                    "prompt": challenge["prompt"], "answer": challenge["answer"],
                    "reward_xp": challenge["reward_xp"], "reward_gold": challenge["reward_gold"],
                    "status": "active", "created_at": now, "expires_at": expires,
                }},
                upsert=True,
            )
        except DuplicateKeyError:
            # A concurrent start created today's unique session; read that winner.
            pass
        session = await self.sessions.find_one({"telegram_id": telegram_id, "day": today})
        if session is None:
            return "unavailable", None
        if session["status"] == "completed":
            return "already_completed", session
        return "started", session

    async def submit_daily(self, telegram_id: int, answer: str) -> tuple[str, dict | None]:
        today = datetime.now(UTC).date().isoformat()
        if await self.players.find_one({"telegram_id": telegram_id}, {"_id": 1}) is None:
            return "no_character", None
        session = await self.sessions.find_one({
            "telegram_id": telegram_id, "day": today,
            "status": {"$in": ["active", "reward_pending"]},
        })
        if session is None:
            completed = await self.sessions.find_one({
                "telegram_id": telegram_id, "day": today, "status": "completed"
            })
            return ("already_completed", completed) if completed else ("no_game", None)
        if session["status"] == "active" and str(answer).strip() != session["answer"]:
            await self.sessions.update_one(
                {"_id": session["_id"], "status": "active"},
                {"$inc": {"attempts": 1}, "$set": {"last_attempt_at": datetime.now(UTC)}},
            )
            return "wrong_answer", session
        claimed = session
        if session["status"] == "active":
            claimed = await self.sessions.find_one_and_update(
                {"_id": session["_id"], "status": "active"},
                {"$set": {"status": "reward_pending", "claimed_at": datetime.now(UTC)}},
                return_document=ReturnDocument.AFTER,
            )
            if claimed is None:
                return "already_completed", session
        reward_key = claimed["challenge_id"].replace(".", "_")
        reward = await self.players.update_one(
            {"telegram_id": telegram_id, f"claimed_minigames.{reward_key}": {"$ne": True}},
            {"$inc": {"experience": claimed.get("reward_xp", 35),
                      "gold": claimed.get("reward_gold", 25)},
             "$set": {f"claimed_minigames.{reward_key}": True}},
        )
        await self.sessions.update_one(
            {"_id": claimed["_id"], "status": "reward_pending"},
            {"$set": {"status": "completed", "completed_at": datetime.now(UTC)}},
        )
        if reward.matched_count != 1:
            return "already_completed", claimed
        return "completed", claimed
