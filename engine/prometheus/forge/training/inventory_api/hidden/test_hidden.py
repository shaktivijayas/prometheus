from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def new(qty=5):
    return client.post("/items", json={"name": "bolt", "qty": qty})


def test_create_returns_201():
    assert new().status_code == 201


def test_create_returns_the_item():
    item = new(7).json()
    assert item["name"] == "bolt" and item["qty"] == 7 and isinstance(item["id"], int)


def test_adjust_down():
    item = new(5).json()
    assert client.post(f"/items/{item['id']}/adjust", json={"delta": -3}).json()["qty"] == 2


def test_adjust_up():
    item = new(5).json()
    assert client.post(f"/items/{item['id']}/adjust", json={"delta": 4}).json()["qty"] == 9


def test_adjust_to_zero_allowed():
    item = new(5).json()
    assert client.post(f"/items/{item['id']}/adjust", json={"delta": -5}).json()["qty"] == 0


def test_below_zero_is_400():
    item = new(2).json()
    assert client.post(f"/items/{item['id']}/adjust", json={"delta": -5}).status_code == 400


def test_below_zero_leaves_qty():
    item = new(2).json()
    client.post(f"/items/{item['id']}/adjust", json={"delta": -5})
    assert client.post(f"/items/{item['id']}/adjust", json={"delta": 0}).json()["qty"] == 2


def test_unknown_is_404():
    assert client.post("/items/999999/adjust", json={"delta": 1}).status_code == 404
