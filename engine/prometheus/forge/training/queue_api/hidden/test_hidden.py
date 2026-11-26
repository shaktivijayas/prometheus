from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_fifo():
    while client.post("/queue/pop").status_code == 200:
        pass
    assert client.get("/queue").json() == {"size": 0, "next": None}
    client.post("/queue", json={"item": "a"})
    assert client.post("/queue", json={"item": "b"}).json() == {"size": 2}
    assert client.get("/queue").json() == {"size": 2, "next": "a"}
    assert client.post("/queue/pop").json() == {"item": "a"}
    assert client.post("/queue/pop").json() == {"item": "b"}
    assert client.post("/queue/pop").status_code == 404
