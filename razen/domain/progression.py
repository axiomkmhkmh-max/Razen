"""Deterministic character progression rules."""

MAX_LEVEL = 100


def xp_to_next(level: int) -> int:
    if level >= MAX_LEVEL:
        return 0
    return 100 + (level - 1) * 35


def calculate_progress(level: int, experience: int, gained: int) -> tuple[int, int, int]:
    if gained < 0:
        raise ValueError("Experience gain cannot be negative")
    total = experience + gained
    while level < MAX_LEVEL:
        required = xp_to_next(level)
        if total < required:
            break
        total -= required
        level += 1
    return level, total, level


def base_stats(level: int) -> dict[str, int]:
    growth = max(0, level - 1)
    return {
        "hp": 100 + growth * 8,
        "mana": 100 + growth * 6,
        "strength": 10 + growth * 2,
        "defense": 10 + growth * 2,
        "speed": 10 + growth,
    }
