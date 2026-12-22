from razen.rpg import books


def test_free_roll_only_gives_normal_books():
    assert {books.BOOKS[books.roll()]["tier"] for _ in range(200)} == {"n"}


def test_wheel_never_repeats_a_legend():
    owned = ["fire"]
    while pool := books.wheel_pool(owned):
        assert books.BOOKS[pool[0]]["tier"] == "l"
        owned.append(pool[0])
    assert len(owned) == 1 + sum(b["tier"] == "l" for b in books.BOOKS.values())


def test_prices():
    assert [books.TIERS[t][4] for t in "nelmx"] == [0, 7, 0, 20, 30]
    assert books.WHEEL_PRICE == 15
