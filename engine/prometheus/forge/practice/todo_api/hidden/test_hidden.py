from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

    def test_create_list_delete():
        r = client.post("/todos", json={"title": "milk"})
        assert r.status_code == 201
        item = r.json()
        assert item["title"] == "milk" and item["done"] is False
        assert any(t["id"] == item["id"] for t in client.get("/todos").json())
        assert client.delete(f"/todos/{item['id']}").status_code == 204
        assert all(t["id"] != item["id"] for t in client.get("/todos").json())

    def test_delete_missing_is_404():
        assert client.delete("/todos/999999").status_code == 404
