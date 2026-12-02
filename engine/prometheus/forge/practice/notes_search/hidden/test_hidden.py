from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_create_returns_201():
    assert client.post("/notes", json={"text": "first note"}).status_code == 201


def test_create_returns_the_note():
    n = client.post("/notes", json={"text": "water plants"}).json()
    assert n["text"] == "water plants" and isinstance(n["id"], int)


def test_list_all():
    client.post("/notes", json={"text": "alpha"})
    client.post("/notes", json={"text": "beta"})
    texts = [n["text"] for n in client.get("/notes").json()]
    assert "alpha" in texts and "beta" in texts


def test_search():
    client.post("/notes", json={"text": "Buy Milk"})
    client.post("/notes", json={"text": "call mom"})
    assert [n["text"] for n in client.get("/notes", params={"q": "milk"}).json()] == ["Buy Milk"]


def test_search_query_ignores_case():
    client.post("/notes", json={"text": "fix the bike"})
    assert [n["text"] for n in client.get("/notes", params={"q": "BIKE"}).json()] == ["fix the bike"]


def test_search_no_match():
    assert client.get("/notes", params={"q": "zzzunseen"}).json() == []
