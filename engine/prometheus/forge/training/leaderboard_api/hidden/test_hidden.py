from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def post(player, score):
    return client.post("/scores", json={"player": player, "score": score})


def test_returns_best():
    assert post("ann", 5).json() == {"player": "ann", "best": 5}


def test_keeps_best_not_latest():
    post("bea", 5)
    assert post("bea", 3).json() == {"player": "bea", "best": 5}


def test_higher_score_replaces():
    post("cy", 5)
    assert post("cy", 8).json()["best"] == 8


def test_sorted_by_best():
    post("top1", 1000)
    post("top2", 2000)
    board = client.get("/leaderboard", params={"limit": 2}).json()
    assert board == [{"player": "top2", "best": 2000}, {"player": "top1", "best": 1000}]


def test_ties_by_name():
    post("zed", 5000)
    post("amy", 5000)
    board = client.get("/leaderboard", params={"limit": 2}).json()
    assert board == [{"player": "amy", "best": 5000}, {"player": "zed", "best": 5000}]


def test_limit():
    assert len(client.get("/leaderboard", params={"limit": 1}).json()) == 1


def test_one_entry_per_player():
    post("dup", 9000)
    post("dup", 8000)
    names = [e["player"] for e in client.get("/leaderboard", params={"limit": 100}).json()]
    assert names.count("dup") == 1
