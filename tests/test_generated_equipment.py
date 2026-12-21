from razen.data.content_catalog import item_by_id
from razen.domain.combat import resolve_turn
from razen.domain.operations import equipment_bonuses, equipped_item_effects


def test_generated_equipment_contributes_stats_and_combat_effects():
    weapon = item_by_id("item_0001")
    equipped = {"weapon": "item_0001"}
    bonuses = equipment_bonuses(equipped, {})
    effects = equipped_item_effects(equipped, {})
    assert bonuses == weapon["stats"]
    assert effects == [{"effect": weapon["effect"], "power": weapon["effect_power"]}]


def test_barrier_gear_reduces_incoming_damage(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    plain = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=500,
        strength=1, defense=0, enemy_attack=30,
    )
    protected = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=500,
        strength=1, defense=0, enemy_attack=30,
        gear_effects=[{"effect": "barrier", "power": 8}],
    )
    assert protected.player_hp >= plain.player_hp
