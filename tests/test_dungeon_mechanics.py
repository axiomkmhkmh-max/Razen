from razen.data.content_catalog import dungeon_by_id, list_catalogue
from razen.domain.dungeon_mechanics import build_stage_profile


def test_all_generated_dungeon_types_have_distinct_stage_profiles():
    profiles = [
        build_stage_profile(dungeon_by_id(f"dungeon_{index:04d}"), 2)
        for index in range(1, 101, 10)
    ]
    assert len({profile["mechanic"] for profile in profiles}) == 10
    assert all(profile["enemy_hp"] > 0 and profile["enemy_attack"] > 0 for profile in profiles)


def test_dungeon_modifiers_change_stage_combat_profile():
    volatile = build_stage_profile(dungeon_by_id("dungeon_0001"), 1)
    sealed = build_stage_profile(dungeon_by_id("dungeon_0011"), 1)
    assert volatile["modifier"] != sealed["modifier"]
    assert (volatile["enemy_hp"], volatile["enemy_attack"]) != (
        sealed["enemy_hp"], sealed["enemy_attack"]
    )


def test_full_boss_and_dungeon_catalogue_pages_are_not_truncated():
    assert len(list_catalogue("boss", 0, 400)) == 400
    assert len(list_catalogue("dungeon", 0, 1000)) == 1000
