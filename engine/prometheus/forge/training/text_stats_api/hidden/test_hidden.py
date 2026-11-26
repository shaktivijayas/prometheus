from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_stats():
    assert client.post("/stats", json={"text": "Hi there. How are you?!"}).json() == {
        "words": 5, "characters": 19, "sentences": 2}
    assert client.post("/stats", json={"text": "no end"}).json()["sentences"] == 1
    assert client.post("/stats", json={"text": ""}).json() == {"words": 0, "characters": 0, "sentences": 0}
