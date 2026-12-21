from razen.domain.combat import resolve_turn


def test_strike_damages_enemy_and_consumes_no_mana(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    result = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=80,
        strength=12, defense=10,
    )
    assert result.enemy_hp < 80
    assert result.player_mana == 50
    assert result.player_hp < 100


def test_guard_reduces_incoming_damage(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    guarded = resolve_turn(
        action="guard", player_hp=100, player_mana=50, enemy_hp=80,
        strength=12, defense=10,
    )
    unguarded = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=80,
        strength=12, defense=10,
    )
    assert guarded.player_hp > unguarded.player_hp


def test_spell_requires_and_spends_mana(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    spell = {"mana": 10, "power": 20, "kind": "attack"}
    result = resolve_turn(
        action="spell", player_hp=100, player_mana=30, enemy_hp=80,
        strength=12, defense=10, spell=spell,
    )
    assert result.player_mana == 20
    assert result.enemy_hp < 80


def test_spell_rejected_when_mana_is_low():
    spell = {"mana": 40, "power": 20, "kind": "attack"}
    result = resolve_turn(
        action="spell", player_hp=100, player_mana=10, enemy_hp=80,
        strength=12, defense=10, spell=spell,
    )
    assert result.message_key == "low_mana"
    assert result.enemy_hp == 80

def test_dodge_reduces_incoming_damage(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    dodged = resolve_turn(
        action="dodge", player_hp=100, player_mana=50, enemy_hp=80,
        strength=12, defense=10,
    )
    normal = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=80,
        strength=12, defense=10,
    )
    assert dodged.player_hp < 100
    assert dodged.player_hp > normal.player_hp


def test_burn_ticks_and_expires(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    result = resolve_turn(
        action="guard", player_hp=100, player_mana=50, enemy_hp=80,
        strength=12, defense=10, enemy_status="burn", enemy_status_turns=1,
    )
    assert result.enemy_hp == 76
    assert result.enemy_status is None


def test_stun_skips_enemy_counterattack(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    result = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=80,
        strength=12, defense=10, enemy_status="stun", enemy_status_turns=1,
    )
    assert result.player_hp == 100

def test_brute_enemy_uses_heavy_attack_on_third_turn(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    normal = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=500,
        strength=1, defense=0, enemy_attack=30, enemy_style="brute", turn_number=1,
    )
    heavy = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=500,
        strength=1, defense=0, enemy_attack=30, enemy_style="brute", turn_number=3,
    )
    assert normal.player_hp - heavy.player_hp == 15


def test_arcane_enemy_drains_mana_on_third_turn(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    result = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=500,
        strength=1, defense=0, enemy_attack=10, enemy_style="arcane", turn_number=3,
    )
    assert result.player_mana == 45


def test_guardian_enemy_has_periodic_defensive_turn(monkeypatch):
    monkeypatch.setattr("razen.domain.combat.secrets.randbelow", lambda _: 0)
    normal = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=500,
        strength=1, defense=0, enemy_attack=30, enemy_style="guardian", turn_number=1,
    )
    guarded = resolve_turn(
        action="strike", player_hp=100, player_mana=50, enemy_hp=500,
        strength=1, defense=0, enemy_attack=30, enemy_style="guardian", turn_number=2,
    )
    assert guarded.player_hp > normal.player_hp
