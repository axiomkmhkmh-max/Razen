from razen.domain.coop import choose_branch, item_power_budget, resolve_raid_round


def test_raid_roles_have_distinct_contributions():
    result = resolve_raid_round(
        {"1": "guard", "2": "heal", "3": "strike", "4": "mark"},
        {"1": "tank", "2": "healer", "3": "striker", "4": "support"},
        500, 60,
    )
    assert result.damage == 40
    assert result.healing == 24
    assert result.shield == 22
    assert result.threat == 13


def test_branching_dungeon_choices_reach_final_node_with_different_modifiers():
    ward = choose_branch("ancient_vault", "sealed_hall", "left")
    cache = choose_branch("ancient_vault", "sealed_hall", "middle")
    assert ward["node"] == cache["node"] == "rune_gallery" or cache["node"] == "sunken_archive"
    assert ward["modifier"] == "ward"
    assert cache["modifier"] == "cache"
    assert choose_branch("ancient_vault", "sealed_hall", "unknown") is None


def test_item_budget_includes_stats_and_effect_power():
    item = {"stats": {"strength": 10, "defense": 5}, "effect_power": 8, "rank_index": 2}
    assert item_power_budget(item) == 23
