from razen.domain.progression import base_stats, calculate_progress, xp_to_next


def test_progression_levels_up_and_keeps_remainder():
    level, xp, _ = calculate_progress(1, 90, 30)
    assert (level, xp) == (2, 20)


def test_progression_can_cross_multiple_levels():
    level, xp, _ = calculate_progress(1, 0, 400)
    assert level > 2
    assert xp >= 0


def test_level_cap_has_no_next_level_requirement():
    assert xp_to_next(100) == 0
    assert base_stats(1)["hp"] == 100
    assert base_stats(5)["hp"] > base_stats(1)["hp"]
