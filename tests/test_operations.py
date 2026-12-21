from razen.domain.operations import cooldown_seconds, equipment_bonuses, valid_equipment


def test_cooldown_rules_are_explicit():
    assert cooldown_seconds("boss_attack") == 8
    assert cooldown_seconds("train") == 30
    assert cooldown_seconds("unknown") == 2


def test_equipment_requires_all_materials():
    item = {"cost": {"crystal": 2, "herb": 1}}
    assert valid_equipment(item, {"crystal": 2, "herb": 1})
    assert not valid_equipment(item, {"crystal": 9, "herb": 0})


def test_equipment_bonuses_stack_by_stat():
    catalogue = {
        "staff": {"stats": {"strength": 3, "mana": 5}},
        "robe": {"stats": {"strength": 1, "defense": 4}},
    }
    assert equipment_bonuses({"weapon": "staff", "armor": "robe"}, catalogue) == {
        "strength": 4, "mana": 5, "defense": 4
    }
