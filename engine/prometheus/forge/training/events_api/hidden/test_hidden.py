from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_range_and_order():
    for title, d in [("b", "2025-03-10"), ("a", "2025-01-05"), ("c", "2025-07-01")]:
        assert client.post("/events", json={"title": title, "date": d}).status_code == 201
    got = client.get("/events", params={"start": "2025-01-01", "end": "2025-03-31"}).json()
    assert [e["title"] for e in got] == ["a", "b"]
    assert [e["title"] for e in client.get("/events").json()][-1] == "c"

def test_bad_date():
    assert client.post("/events", json={"title": "x", "date": "2025-13-40"}).status_code == 422
