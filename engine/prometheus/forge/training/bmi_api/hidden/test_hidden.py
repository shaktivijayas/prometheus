from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def bmi(w, h):
    return client.get("/bmi", params={"weight": w, "height": h})


def test_normal():
    assert bmi(70, 1.75).json() == {"bmi": 22.9, "category": "normal"}


def test_underweight():
    assert bmi(50, 1.8).json()["category"] == "underweight"


def test_overweight():
    assert bmi(85, 1.75).json()["category"] == "overweight"


def test_obese():
    assert bmi(95, 1.7).json()["category"] == "obese"


def test_rounded_to_one_decimal():
    assert bmi(95, 1.7).json()["bmi"] == 32.9


def test_zero_weight_is_400():
    assert bmi(0, 1.7).status_code == 400


def test_negative_height_is_400():
    assert bmi(70, -1.7).status_code == 400
