from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_split():
    assert client.get("/split", params={"total": 100, "people": 4, "tip": 10}).json() == {
        "tip": 10.0, "grand_total": 110.0, "per_person": 27.5}
    assert client.get("/split", params={"total": 10, "people": 3}).json()["per_person"] == 3.33

def test_bad():
    assert client.get("/split", params={"total": 10, "people": 0}).status_code == 400
