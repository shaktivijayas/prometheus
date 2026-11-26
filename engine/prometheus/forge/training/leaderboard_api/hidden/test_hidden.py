from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_best_and_order():
    client.post("/scores", json={"player": "ann", "score": 5})
    assert client.post("/scores", json={"player": "ann", "score": 3}).json() == {"player": "ann", "best": 5}
    client.post("/scores", json={"player": "bob", "score": 9})
    client.post("/scores", json={"player": "cat", "score": 5})
    board = client.get("/leaderboard", params={"limit": 3}).json()
    assert board == [{"player": "bob", "best": 9}, {"player": "ann", "best": 5}, {"player": "cat", "best": 5}]
    assert len(client.get("/leaderboard", params={"limit": 1}).json()) == 1
