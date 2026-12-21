from datetime import date

from razen.domain.minigames import daily_challenge


def test_daily_challenge_is_stable_for_player_and_date():
    day = date(2026, 12, 21)
    assert daily_challenge(123, day) == daily_challenge(123, day)
    assert daily_challenge(123, day)["challenge_id"].endswith("2026-12-21")


def test_daily_challenge_rotates_through_multiple_game_types():
    kinds = {daily_challenge(player_id, date(2026, 12, 21))["kind"]
             for player_id in range(1, 200)}
    assert kinds == {"daily_math", "number_sequence", "square_sequence", "missing_factor"}


def test_daily_challenge_answer_is_numeric_and_rewards_scale_by_type():
    challenges = [daily_challenge(player_id, date(2026, 12, 21))
                  for player_id in range(1, 200)]
    assert all(challenge["answer"].isdigit() for challenge in challenges)
    assert len({challenge["reward_xp"] for challenge in challenges}) == 4
