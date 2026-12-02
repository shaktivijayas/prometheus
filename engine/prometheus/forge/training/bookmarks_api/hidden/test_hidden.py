from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def add(url, tags):
    return client.post("/bookmarks", json={"url": url, "tags": tags})


def test_add_returns_201():
    assert add("https://a.org", ["news"]).status_code == 201


def test_add_returns_the_bookmark():
    b = add("http://b.org", ["x", "y"]).json()
    assert b["url"] == "http://b.org" and b["tags"] == ["x", "y"] and isinstance(b["id"], int)


def test_list_all():
    add("https://c.org", [])
    assert "https://c.org" in [b["url"] for b in client.get("/bookmarks").json()]


def test_filter_by_tag():
    add("https://d.org", ["zzfun"])
    add("https://e.org", ["zzwork"])
    assert [b["url"] for b in client.get("/bookmarks", params={"tag": "zzfun"}).json()] == ["https://d.org"]


def test_bookmark_with_several_tags_found_by_each():
    add("https://f.org", ["qq1", "qq2"])
    assert [b["url"] for b in client.get("/bookmarks", params={"tag": "qq2"}).json()] == ["https://f.org"]


def test_rejects_other_scheme():
    assert add("ftp://x", []).status_code == 422


def test_rejects_no_scheme():
    assert add("example.org", []).status_code == 422
