from razen.data.content_catalog import boss_by_id
from razen.domain.boss_combat import resolve_boss_round


def test_generated_boss_uses_phase_two_and_enrage_damage():
    boss = boss_by_id("boss_0400")
    result = resolve_boss_round(
        boss=boss, boss_hp=boss["hp"] // 2, player_hp=1000, player_mana=100,
        strength=30, defense=10, action="guard", turn=boss["enrage_turn"],
    )
    assert result["phase"] == 2
    assert result["boss_skill"]
    assert result["player_hp"] < 1000


def test_boss_fight_spell_checks_mana_without_consuming_turn():
    boss = boss_by_id("boss_0001")
    result = resolve_boss_round(
        boss=boss, boss_hp=boss["hp"], player_hp=100, player_mana=0,
        strength=10, defense=5, action="spell", turn=1,
        spell={"mana": 10, "kind": "attack", "power": 20},
    )
    assert result["message"] == "low_mana"
    assert result["player_hp"] == 100
    assert result["boss_hp"] == boss["hp"]


def test_guard_reduces_boss_incoming_damage():
    boss = boss_by_id("boss_0002")
    strike = resolve_boss_round(
        boss=boss, boss_hp=boss["hp"], player_hp=500, player_mana=100,
        strength=1, defense=0, action="strike", turn=1,
    )
    guard = resolve_boss_round(
        boss=boss, boss_hp=boss["hp"], player_hp=500, player_mana=100,
        strength=1, defense=0, action="guard", turn=1,
    )
    assert guard["player_hp"] > strike["player_hp"]
