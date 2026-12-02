from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def add(title, date):
    return client.post("/events", json={"title": title, "date": date})


def test_create_returns_201_with_id():
    r = add("x", "2030-01-01")
    assert r.status_code == 201 and "id" in r.json() and r.json()["title"] == "x"


def test_invalid_date_is_422():
    assert add("x", "2025-13-40").status_code == 422


def test_not_a_date_is_422():
    assert add("x", "tomorrow").status_code == 422


def test_range_inclusive():
    for t, d in [("r1", "2021-03-01"), ("r2", "2021-03-31"), ("r3", "2021-04-01")]:
        add(t, d)
    got = client.get("/events", params={"start": "2021-03-01", "end": "2021-03-31"}).json()
    assert [e["title"] for e in got] == ["r1", "r2"]


def test_sorted_by_date():
    for t, d in [("b", "2025-03-10"), ("a", "2025-01-05"), ("c", "2025-07-01")]:
        add(t, d)
    got = client.get("/events", params={"start": "2025-01-01", "end": "2025-12-31"}).json()
    assert [e["title"] for e in got] == ["a", "b", "c"]


def test_only_start():
    add("late", "2099-06-01")
    got = client.get("/events", params={"start": "2099-01-01"}).json()
    assert [e["title"] for e in got] == ["late"]


def test_only_end():
    add("early", "1901-06-01")
    got = client.get("/events", params={"end": "1901-12-31"}).json()
    assert [e["title"] for e in got] == ["early"]
