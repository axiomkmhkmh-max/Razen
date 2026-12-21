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


def test_boss_uses_distinct_cooldown_abilities():
    boss = boss_by_id("boss_0001")
    skills = []
    for turn in (2, 3, 4, 5):
        result = resolve_boss_round(
            boss=boss, boss_hp=boss["hp"], player_hp=1000, player_mana=100,
            strength=1, defense=0, action="guard", turn=turn,
        )
        skills.append(result["boss_skill"])
    assert len(set(skills)) == 4
    assert all(skill != "basic_attack" for skill in skills)


def test_boss_ability_profiles_differ_by_archetype():
    brute = boss_by_id("boss_0001")
    assassin = boss_by_id("boss_0004")
    assert [skill["kind"] for skill in brute["skills"]] != [
        skill["kind"] for skill in assassin["skills"]
    ]


def test_boss_stun_ability_reduces_player_attack(monkeypatch):
    monkeypatch.setattr("razen.domain.boss_combat.secrets.randbelow", lambda _: 0)
    boss = boss_by_id("boss_0006")
    normal = resolve_boss_round(
        boss=boss, boss_hp=boss["hp"], player_hp=1000, player_mana=100,
        strength=20, defense=0, action="strike", turn=1,
    )
    stunned = resolve_boss_round(
        boss=boss, boss_hp=boss["hp"], player_hp=1000, player_mana=100,
        strength=20, defense=0, action="strike", turn=5,
    )
    assert stunned["boss_hp"] > normal["boss_hp"]
    assert stunned["boss_skill"].endswith("ability_3")
