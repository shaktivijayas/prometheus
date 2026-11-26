from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_adjust():
    item = client.post("/items", json={"name": "bolt", "qty": 5}).json()
    assert client.post(f"/items/{item['id']}/adjust", json={"delta": -3}).json()["qty"] == 2
    assert client.post(f"/items/{item['id']}/adjust", json={"delta": -5}).status_code == 400
    assert client.post(f"/items/{item['id']}/adjust", json={"delta": 0}).json()["qty"] == 2

def test_unknown():
    assert client.post("/items/9999/adjust", json={"delta": 1}).status_code == 404
