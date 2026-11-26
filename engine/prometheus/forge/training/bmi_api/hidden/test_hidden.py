from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_bmi():
    r = client.get("/bmi", params={"weight": 70, "height": 1.75}).json()
    assert r == {"bmi": 22.9, "category": "normal"}
    assert client.get("/bmi", params={"weight": 50, "height": 1.8}).json()["category"] == "underweight"
    assert client.get("/bmi", params={"weight": 95, "height": 1.7}).json()["category"] == "obese"

def test_bad_input():
    assert client.get("/bmi", params={"weight": 0, "height": 1.7}).status_code == 400
