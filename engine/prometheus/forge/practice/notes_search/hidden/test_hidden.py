from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

    def test_search():
        assert client.post("/notes", json={"text": "Buy Milk"}).status_code == 201
        client.post("/notes", json={"text": "call mom"})
        found = client.get("/notes", params={"q": "milk"}).json()
        assert [n["text"] for n in found] == ["Buy Milk"]
        assert len(client.get("/notes").json()) >= 2
