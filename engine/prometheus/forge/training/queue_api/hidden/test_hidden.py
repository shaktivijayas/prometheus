from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def drain():
    while client.post("/queue/pop").status_code == 200:
        pass


def test_empty_queue():
    drain()
    assert client.get("/queue").json() == {"size": 0, "next": None}


def test_push_returns_size():
    drain()
    client.post("/queue", json={"item": "a"})
    assert client.post("/queue", json={"item": "b"}).json() == {"size": 2}


def test_peek_is_front():
    drain()
    client.post("/queue", json={"item": "a"})
    client.post("/queue", json={"item": "b"})
    assert client.get("/queue").json() == {"size": 2, "next": "a"}


def test_pop_first_in_first_out():
    drain()
    client.post("/queue", json={"item": "a"})
    client.post("/queue", json={"item": "b"})
    assert client.post("/queue/pop").json() == {"item": "a"}
    assert client.post("/queue/pop").json() == {"item": "b"}


def test_pop_shrinks():
    drain()
    client.post("/queue", json={"item": "a"})
    client.post("/queue/pop")
    assert client.get("/queue").json()["size"] == 0


def test_pop_empty_is_404():
    drain()
    assert client.post("/queue/pop").status_code == 404
