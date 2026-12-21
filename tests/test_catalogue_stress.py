from razen.data.content_catalog import boss_by_id, dungeon_by_id, item_by_id
from razen.domain.economy_balance import item_power_score


def test_full_catalogue_has_complete_functional_metadata():
    for index in range(1, 401):
        boss = boss_by_id(f"boss_{index:04d}")
        assert boss and boss["hp"] > 0 and boss["attack"] > 0
        assert len(boss["skills"]) == 4
        assert all(skill["power"] > 0 and skill["cooldown"] > 0 for skill in boss["skills"])
    for index in range(1, 1001):
        dungeon = dungeon_by_id(f"dungeon_{index:04d}")
        assert dungeon and dungeon["stages"] >= 3
        assert dungeon["energy_cost"] > 0 and dungeon["reward_xp"] > 0
        assert dungeon["mechanics"]
    for index in range(1, 20001):
        item = item_by_id(f"item_{index:04d}")
        assert item and item["stats"] and item["effect"]
        assert item["craft_cost"] and item["sell_value"] > 0
        assert item_power_score(item) > 0
