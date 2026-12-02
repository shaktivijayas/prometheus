from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_create_returns_201():
    assert client.post("/todos", json={"title": "milk"}).status_code == 201


def test_create_returns_the_item():
    item = client.post("/todos", json={"title": "eggs"}).json()
    assert item["title"] == "eggs" and item["done"] is False and isinstance(item["id"], int)


def test_ids_are_unique():
    a = client.post("/todos", json={"title": "a"}).json()["id"]
    b = client.post("/todos", json={"title": "b"}).json()["id"]
    assert a != b


def test_list_has_created_item():
    item = client.post("/todos", json={"title": "bread"}).json()
    assert any(t["id"] == item["id"] and t["title"] == "bread" for t in client.get("/todos").json())


def test_delete_returns_204():
    item = client.post("/todos", json={"title": "tea"}).json()
    assert client.delete(f"/todos/{item['id']}").status_code == 204


def test_deleted_item_is_gone():
    item = client.post("/todos", json={"title": "jam"}).json()
    client.delete(f"/todos/{item['id']}")
    assert all(t["id"] != item["id"] for t in client.get("/todos").json())


def test_delete_missing_is_404():
    assert client.delete("/todos/999999").status_code == 404
