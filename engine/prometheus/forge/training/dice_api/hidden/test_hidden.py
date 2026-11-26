from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_rolls_in_range():
    r = client.get("/roll", params={"sides": 6, "count": 50}).json()
    assert len(r["rolls"]) == 50 and all(1 <= x <= 6 for x in r["rolls"]) and r["total"] == sum(r["rolls"])

def test_seed_repeats():
    a = client.get("/roll", params={"sides": 20, "count": 5, "seed": 7}).json()
    assert a == client.get("/roll", params={"sides": 20, "count": 5, "seed": 7}).json()

def test_bad():
    assert client.get("/roll", params={"sides": 1}).status_code == 400
    assert client.get("/roll", params={"count": 0}).status_code == 400
