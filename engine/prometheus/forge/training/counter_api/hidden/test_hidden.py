from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_inc_get_reset():
    assert client.get("/counters/a").json() == {"name": "a", "value": 0}
    client.post("/counters/a/inc")
    assert client.post("/counters/a/inc").json() == {"name": "a", "value": 2}
    assert client.delete("/counters/a").status_code == 204
    assert client.get("/counters/a").json()["value"] == 0
