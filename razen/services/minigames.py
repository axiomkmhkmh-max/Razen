"""Persistent daily mini-game service with single-claim rewards."""
from datetime import UTC, date, datetime, timedelta

from pymongo import ASCENDING, ReturnDocument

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
        today = date.today().isoformat()
        challenge = daily_challenge(telegram_id, date.today())
        now = datetime.now(UTC)
        expires = datetime.combine(date.today() + timedelta(days=1), datetime.min.time(), UTC)
        await self.sessions.update_one(
            {"telegram_id": telegram_id, "day": today},
            {"$setOnInsert": {
                "telegram_id": telegram_id, "day": today, "challenge_id": challenge["challenge_id"],
                "kind": challenge["kind"], "prompt": challenge["prompt"],
                "answer": challenge["answer"], "status": "active", "created_at": now,
                "expires_at": expires,
            }},
            upsert=True,
        )
        session = await self.sessions.find_one({"telegram_id": telegram_id, "day": today})
        if session["status"] == "completed":
            return "already_completed", session
        return "started", session

    async def submit_daily(self, telegram_id: int, answer: str) -> tuple[str, dict | None]:
        today = date.today().isoformat()
        session = await self.sessions.find_one({
            "telegram_id": telegram_id, "day": today, "status": "active"
        })
        if session is None:
            return "no_game", None
        if str(answer).strip() != session["answer"]:
            await self.sessions.update_one(
                {"_id": session["_id"], "status": "active"},
                {"$inc": {"attempts": 1}, "$set": {"last_attempt_at": datetime.now(UTC)}},
            )
            return "wrong_answer", session
        claimed = await self.sessions.find_one_and_update(
            {"_id": session["_id"], "status": "active"},
            {"$set": {"status": "completed", "completed_at": datetime.now(UTC)}},
            return_document=ReturnDocument.AFTER,
        )
        if claimed is None:
            return "already_completed", session
        await self.players.update_one(
            {"telegram_id": telegram_id},
            {"$inc": {"experience": claimed.get("reward_xp", 35),
                      "gold": claimed.get("reward_gold", 25)}},
        )
        return "completed", claimed
