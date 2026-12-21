from razen.data.grimoires import RARITIES
from razen.domain.grimoire import roll_grimoire


def test_grimoire_roll_uses_known_rarity_and_affinity():
    rarity_keys = {item.key for item in RARITIES}
    affinity_keys = {"fire", "water", "wind", "earth", "lightning", "plant", "creation", "reinforcement"}

    for _ in range(100):
        award = roll_grimoire()
        assert award.rarity.key in rarity_keys
        assert award.affinity_key in affinity_keys
        assert award.rarity.weight > 0


def test_rarity_weights_are_positive():
    assert all(item.weight > 0 for item in RARITIES)
    assert sum(item.weight for item in RARITIES) == 100
