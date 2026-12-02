from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def roll(**p):
    return client.get("/roll", params=p)


def test_count_rolls():
    assert len(roll(sides=6, count=50).json()["rolls"]) == 50


def test_rolls_in_range():
    assert all(1 <= x <= 6 for x in roll(sides=6, count=100).json()["rolls"])


def test_total_is_sum():
    r = roll(sides=6, count=10).json()
    assert r["total"] == sum(r["rolls"])


def test_defaults_one_d6():
    r = roll().json()
    assert len(r["rolls"]) == 1 and 1 <= r["rolls"][0] <= 6


def test_seed_repeats():
    assert roll(sides=20, count=5, seed=7).json() == roll(sides=20, count=5, seed=7).json()


def test_different_seeds_can_differ():
    rolls = {tuple(roll(sides=20, count=5, seed=s).json()["rolls"]) for s in range(5)}
    assert len(rolls) > 1


def test_one_side_is_400():
    assert roll(sides=1).status_code == 400


def test_count_zero_is_400():
    assert roll(count=0).status_code == 400


def test_count_over_100_is_400():
    assert roll(count=101).status_code == 400
