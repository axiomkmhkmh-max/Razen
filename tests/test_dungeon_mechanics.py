from razen.data.content_catalog import dungeon_by_id, list_catalogue
from razen.domain.dungeon_mechanics import build_stage_profile


def test_all_generated_dungeon_types_have_distinct_stage_profiles():
    profiles = [
        build_stage_profile(dungeon_by_id(f"dungeon_{index:04d}"), 2)
        for index in range(1, 11)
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


def test_each_dungeon_mechanic_has_a_real_effect():
    from razen.domain.dungeon_mechanics import apply_stage_mechanic

    base = {
        "player_hp": 100, "player_mana": 100, "enemy_hp": 100,
        "damage": 20, "spell_power": 30,
    }
    attrition = apply_stage_mechanic(
        profile={"mechanic": "attrition", "hazard_damage": 30},
        turn=3, action="strike", **base,
    )
    ambush = apply_stage_mechanic(
        profile={"mechanic": "ambush_window", "hazard_damage": 30},
        turn=2, action="dodge", **base,
    )
    trial = apply_stage_mechanic(
        profile={"mechanic": "affinity_trial", "hazard_damage": 30},
        turn=2, action="spell", **base,
    )
    assert attrition["player_hp"] < 100
    assert ambush["enemy_hp"] < 100
    assert trial["enemy_hp"] < 100


def test_all_ten_dungeon_mechanics_modify_a_combat_resource():
    from razen.domain.dungeon_mechanics import apply_stage_mechanic

    common = {
        "player_hp": 100, "player_mana": 100, "enemy_hp": 100,
        "damage": 20, "spell_power": 40,
    }
    cases = {
        "wave_pressure": (3, "strike"),
        "rune_instability": (1, "spell"),
        "attrition": (3, "strike"),
        "ambush_window": (2, "dodge"),
        "fortified_wave": (1, "strike"),
        "affinity_trial": (1, "spell"),
        "rift_surge": (4, "guard"),
        "maze_pressure": (1, "strike"),
        "raid_phase": (3, "guard"),
        "expedition_hazard": (4, "guard"),
    }
    for mechanic, (turn, action) in cases.items():
        result = apply_stage_mechanic(
            profile={"mechanic": mechanic, "hazard_damage": 30},
            turn=turn, action=action, **common,
        )
        assert result != {
            "player_hp": 100, "player_mana": 100, "enemy_hp": 100
        }, mechanic
