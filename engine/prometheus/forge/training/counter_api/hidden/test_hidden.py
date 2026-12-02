from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_new_counter_is_zero():
    assert client.get("/counters/fresh").json() == {"name": "fresh", "value": 0}


def test_inc_returns_value():
    assert client.post("/counters/one/inc").json() == {"name": "one", "value": 1}


def test_inc_adds_up():
    client.post("/counters/two/inc")
    assert client.post("/counters/two/inc").json() == {"name": "two", "value": 2}


def test_get_after_inc():
    client.post("/counters/g/inc")
    assert client.get("/counters/g").json() == {"name": "g", "value": 1}


def test_counters_are_separate():
    client.post("/counters/s1/inc")
    assert client.get("/counters/s2").json()["value"] == 0


def test_delete_returns_204():
    client.post("/counters/d/inc")
    assert client.delete("/counters/d").status_code == 204


def test_delete_resets():
    client.post("/counters/r/inc")
    client.delete("/counters/r")
    assert client.get("/counters/r").json()["value"] == 0
