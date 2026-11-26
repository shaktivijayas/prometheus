from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_put_get_delete():
    assert client.put("/kv/b", json={"value": [1, 2]}).json() == {"key": "b", "value": [1, 2]}
    client.put("/kv/a", json={"value": {"x": 1}})
    assert client.get("/kv/a").json()["value"] == {"x": 1}
    assert client.get("/kv").json()[:2] == ["a", "b"]
    assert client.delete("/kv/a").status_code == 204
    assert client.get("/kv/a").status_code == 404 and client.delete("/kv/a").status_code == 404
