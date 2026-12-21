"""Pure deterministic daily mini-game challenge generation."""
from __future__ import annotations

import hashlib
from datetime import date


def daily_challenge(telegram_id: int, day: date) -> dict:
    seed = hashlib.sha256(f"razen:{telegram_id}:{day.isoformat()}".encode()).digest()
    a = 7 + seed[0] % 19
    b = 5 + seed[1] % 17
    c = 3 + seed[2] % 13
    operation = seed[3] % 3
    if operation == 0:
        prompt = f"{a} + {b} × 2 - {c}"
        answer = a + b * 2 - c
    elif operation == 1:
        prompt = f"({a} + {b}) × 2 - {c}"
        answer = (a + b) * 2 - c
    else:
        prompt = f"{a} × {b} - {c} × 2"
        answer = a * b - c * 2
    return {
        "challenge_id": f"daily_math:{telegram_id}:{day.isoformat()}",
        "kind": "daily_math",
        "prompt": prompt,
        "answer": str(answer),
        "reward_xp": 35,
        "reward_gold": 25,
    }
