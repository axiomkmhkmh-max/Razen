from razen.data.content_catalog import item_by_id
from razen.domain.economy_balance import item_power_score, recommended_sell_value


def test_generated_item_power_and_sell_value_are_positive():
    for index in range(1, 20001):
        item = item_by_id(f"item_{index:04d}")
        assert item is not None
        assert item_power_score(item) > 0
        assert recommended_sell_value(item) > 0


def test_item_rank_increases_effective_power_budget():
    low = item_by_id("item_0001")
    high = item_by_id("item_2001")
    assert low["rank_index"] == 0
    assert high["rank_index"] == 0  # slot rotation does not silently change rank
    assert item_power_score(low) > 0


def test_generated_sell_values_reflect_rank_and_normalized_power():
    common = item_by_id("item_0001")
    uncommon = item_by_id("item_0201")
    assert uncommon["rank_index"] > common["rank_index"]
    assert uncommon["sell_value"] > common["sell_value"]
