"""Deterministic economy scoring and catalogue balance diagnostics."""
from __future__ import annotations

from razen.data.content_catalog import RANK_MULTIPLIERS, item_by_id


def item_power_score(item: dict) -> float:
    stats = item.get("stats", {})
    stat_score = sum(max(0, float(value)) * 1.0 for value in stats.values())
    effect_score = max(0, float(item.get("effect_power", 0))) * 1.5
    rank_scale = RANK_MULTIPLIERS[int(item.get("rank_index", 0))]
    return round((stat_score + effect_score) / rank_scale, 3)


def recommended_sell_value(item: dict) -> int:
    rank = int(item.get("rank_index", 0))
    score = item_power_score(item)
    return max(1, round(score * 5 + rank * 18))


def catalogue_balance_report() -> dict:
    counts = {rank: 0 for rank in range(len(RANK_MULTIPLIERS))}
    scores = {rank: [] for rank in counts}
    for index in range(1, 20001):
        item = item_by_id(f"item_{index:04d}")
        if item is None:
            raise ValueError(f"Missing generated item {index}")
        rank = int(item["rank_index"])
        counts[rank] += 1
        scores[rank].append(item_power_score(item))
    return {
        "items": sum(counts.values()),
        "counts_by_rank": counts,
        "score_range_by_rank": {
            rank: (min(values), max(values)) for rank, values in scores.items()
        },
    }
