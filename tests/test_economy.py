from razen.domain.economy import can_afford, valid_listing


def test_crafting_checks_all_materials():
    assert can_afford({"herb": 3, "crystal": 1}, {"herb": 2, "crystal": 1})
    assert not can_afford({"herb": 3, "crystal": 0}, {"herb": 2, "crystal": 1})


def test_market_listing_bounds():
    assert valid_listing("mana_potion", 1, 25)
    assert not valid_listing("", 1, 25)
    assert not valid_listing("mana_potion", 0, 25)
    assert not valid_listing("mana_potion", 100, 25)
    assert not valid_listing("mana_potion", 1, 0)
