from razen.data.content_catalog import boss_by_id, item_by_id
from razen.domain.boss_combat import resolve_boss_round
from razen.domain.combat import resolve_turn


def test_generated_stat_lines_change_player_combat(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    base = resolve_turn(
        action="strike", player_hp=100, player_mana=40, enemy_hp=500,
        strength=10, defense=0, enemy_attack=30,
    )
    accurate = resolve_turn(
        action="strike", player_hp=100, player_mana=40, enemy_hp=500,
        strength=10, defense=0, enemy_attack=30, accuracy=30,
    )
    evasive = resolve_turn(
        action="strike", player_hp=100, player_mana=40, enemy_hp=500,
        strength=10, defense=0, enemy_attack=30, evasion=20,
    )
    assert accurate.damage > base.damage
    assert evasive.player_hp > base.player_hp


def test_magic_power_and_max_hp_apply_to_spells():
    result = resolve_turn(
        action="spell", player_hp=60, player_mana=50, enemy_hp=500,
        strength=10, defense=0, enemy_attack=10,
        spell={"kind": "attack", "mana": 5, "power": 20},
        magic_power=18,
    )
    healed = resolve_turn(
        action="spell", player_hp=90, player_mana=50, enemy_hp=500,
        strength=10, defense=0, enemy_attack=10,
        spell={"kind": "heal", "mana": 5, "power": 50},
        max_hp=110,
    )
    assert result.damage >= 38
    assert healed.player_hp == 110


def test_boss_equipment_barrier_and_critical_are_applied(monkeypatch):
    monkeypatch.setattr("razen.domain.boss_combat.secrets.randbelow", lambda _: 0)
    boss = boss_by_id("boss_0001")
    plain = resolve_boss_round(
        boss=boss, boss_hp=boss["hp"], player_hp=500, player_mana=100,
        strength=10, defense=0, action="strike", turn=1,
    )
    equipped = resolve_boss_round(
        boss=boss, boss_hp=boss["hp"], player_hp=500, player_mana=100,
        strength=10, defense=0, action="strike", turn=1,
        gear_effects=[{"effect": "barrier", "power": 10}],
        critical=40,
    )
    assert equipped["boss_hp"] < plain["boss_hp"]
    assert equipped["player_hp"] >= plain["player_hp"]


def test_twenty_thousand_items_cover_every_rank_slot_and_family():
    items = [item_by_id(f"item_{index:04d}") for index in range(1, 20001)]
    assert len(items) == 20000
    assert len({item["id"] for item in items}) == 20000
    assert len({item["rank"] for item in items}) == 10
    assert len({item["slot"] for item in items}) == 10
    assert len({item["family"] for item in items}) == 20
    assert all(item["stats"] and item["effect"] and item["craft_cost"] for item in items)
