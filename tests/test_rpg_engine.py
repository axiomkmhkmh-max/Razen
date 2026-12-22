import random

from razen.rpg import engine


def test_guard_reduces_heavy_hit():
    battle = engine.new_battle("forest", 1, random.Random(1)) | {"intent": "heavy"}
    guarded = engine.play(battle, "guard", 1, random.Random(2))[0]
    open_hit = engine.play(battle, "attack", 1, random.Random(2))[0]
    assert guarded["hp"] > open_hit["hp"]


def test_spell_needs_mana():
    battle = engine.new_battle("forest", 1) | {"mana": 0}
    assert engine.play(battle, "spell", 1)[2] == "refused"


def test_reward_levels_up():
    level, xp, gained, gold = engine.reward(1, 50, 1)
    assert (level, xp, gained, gold) == (2, 18, 28, 14)


def test_fight_always_ends():
    for region in engine.REGIONS:
        battle, status = engine.new_battle(region, 8, random.Random(3)), "fight"
        for _ in range(100):
            battle, _, status = engine.play(battle, "attack", 8, random.Random(4))
            if status != "fight":
                break
        assert status in {"won", "lost"}
