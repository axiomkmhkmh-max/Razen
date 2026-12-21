from razen.data.content_catalog import (
    boss_by_id,
    catalogue_counts,
    dungeon_by_id,
    item_by_id,
    list_catalogue,
)


def test_catalogue_has_requested_cardinalities_and_stable_ids():
    assert catalogue_counts() == {"bosses": 400, "dungeons": 1000, "items": 20000}
    assert boss_by_id("boss_0001")["hp"] > 0
    assert boss_by_id("boss_0400")["skills"]
    assert dungeon_by_id("dungeon_1000")["mechanics"]
    assert item_by_id("item_20000")["stats"]


def test_catalogue_rejects_out_of_range_or_malformed_ids():
    assert boss_by_id("boss_0401") is None
    assert dungeon_by_id("dungeon_0000") is None
    assert item_by_id("item_20001") is None


def test_generated_items_have_real_stats_effects_and_economy_values():
    items = list_catalogue("item", 0, 100)
    assert len(items) == 100
    assert all(item["stats"] and item["effect"] and item["sell_value"] > 0 for item in items)
    assert len({item["id"] for item in items}) == 100


def test_generated_bosses_have_unique_profiles_and_skill_sets():
    bosses = list_catalogue("boss", 0, 400)
    assert len(bosses) == 400
    assert len({boss["archetype"] for boss in bosses}) == 10
    assert all(len(boss["skills"]) >= 4 and boss["attack"] > 0 for boss in bosses)
    ability_ids = [skill["id"] for boss in bosses for skill in boss["skills"]]
    assert len(ability_ids) == len(set(ability_ids))
    assert all(skill["power"] > 0 for boss in bosses for skill in boss["skills"])


def test_all_generated_entries_have_unique_player_facing_names():
    bosses = list_catalogue("boss", 0, 400)
    dungeons = list_catalogue("dungeon", 0, 1000)
    assert len({boss["name_en"] for boss in bosses}) == 400
    assert len({dungeon["name_en"] for dungeon in dungeons}) == 1000
    item_names = set()
    for offset in range(0, 20000, 100):
        item_names.update(item["name_en"] for item in list_catalogue("item", offset, 100))
    assert len(item_names) == 20000


def test_all_20000_items_cover_every_rank_slot_family_material_and_effect():
    items = [
        item
        for offset in range(0, 20000, 100)
        for item in list_catalogue("item", offset, 100)
    ]
    assert len(items) == 20000
    assert len({item["rank"] for item in items}) == 10
    assert len({item["slot"] for item in items}) == 10
    assert len({item["family"] for item in items}) == 20
    assert len({item["material"] for item in items}) == 10
    assert len({item["effect"] for item in items}) == 10
    assert all(
        item["stats"] and item["effect_power"] > 0 and item["sell_value"] > 0
        and all(amount > 0 for amount in item["craft_cost"].values())
        for item in items
    )


def test_boss_variants_have_different_stats_and_ability_rotations():
    bosses = [boss_by_id(f"boss_{index:04d}") for index in (1, 11, 21, 31)]
    assert len({boss["hp"] for boss in bosses}) == 4
    assert len({boss["attack"] for boss in bosses}) == 4
    assert len({tuple(skill["kind"] for skill in boss["skills"]) for boss in bosses}) == 4
