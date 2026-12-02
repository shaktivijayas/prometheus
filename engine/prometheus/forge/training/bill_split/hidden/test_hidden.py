from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def split(**p):
    return client.get("/split", params=p)


def test_with_tip():
    assert split(total=100, people=4, tip=10).json() == {"tip": 10.0, "grand_total": 110.0, "per_person": 27.5}


def test_tip_defaults_to_zero():
    assert split(total=50, people=2).json() == {"tip": 0.0, "grand_total": 50.0, "per_person": 25.0}


def test_rounded_to_cents():
    assert split(total=10, people=3).json()["per_person"] == 3.33


def test_fractional_tip():
    assert split(total=80, people=2, tip=12.5).json() == {"tip": 10.0, "grand_total": 90.0, "per_person": 45.0}


def test_one_person():
    assert split(total=20, people=1, tip=0).json()["per_person"] == 20.0


def test_zero_people_is_400():
    assert split(total=10, people=0).status_code == 400


def test_negative_total_is_400():
    assert split(total=-5, people=2).status_code == 400
