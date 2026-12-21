"""Deterministic daily mini-game challenge generation."""
from __future__ import annotations

import hashlib
from datetime import date


def daily_challenge(telegram_id: int, day: date) -> dict:
    seed = hashlib.sha256(f"razen:{telegram_id}:{day.isoformat()}".encode()).digest()
    kind = seed[3] % 4
    if kind == 0:
        a = 7 + seed[0] % 19
        b = 5 + seed[1] % 17
        c = 3 + seed[2] % 13
        prompt = f"{a} + {b} × 2 - {c}"
        answer = a + b * 2 - c
        challenge_kind = "daily_math"
    elif kind == 1:
        start = 3 + seed[0] % 10
        step = 2 + seed[1] % 5
        prompt = f"{start}, {start + step}, {start + 2 * step}, ?"
        answer = start + 3 * step
        challenge_kind = "number_sequence"
    elif kind == 2:
        base = 2 + seed[0] % 7
        prompt = f"{base * base}, {(base + 1) ** 2}, {(base + 2) ** 2}, ?"
        answer = (base + 3) ** 2
        challenge_kind = "square_sequence"
    else:
        factor = 2 + seed[0] % 11
        result = factor * (3 + seed[1] % 9)
        prompt = f"{factor} × ? = {result}"
        answer = result // factor
        challenge_kind = "missing_factor"
    return {
        "challenge_id": f"{challenge_kind}:{telegram_id}:{day.isoformat()}",
        "kind": challenge_kind,
        "prompt": prompt,
        "answer": str(answer),
        "reward_xp": 35 + kind * 5,
        "reward_gold": 25 + kind * 3,
    }
