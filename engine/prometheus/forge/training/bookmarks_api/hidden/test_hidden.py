from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_add_and_filter():
    r = client.post("/bookmarks", json={"url": "https://a.org", "tags": ["news"]})
    assert r.status_code == 201 and r.json()["url"] == "https://a.org" and isinstance(r.json()["id"], int)
    client.post("/bookmarks", json={"url": "https://b.org", "tags": ["fun"]})
    assert [b["url"] for b in client.get("/bookmarks", params={"tag": "fun"}).json()] == ["https://b.org"]
    assert len(client.get("/bookmarks").json()) >= 2

def test_rejects_bad_url():
    assert client.post("/bookmarks", json={"url": "ftp://x", "tags": []}).status_code == 422
