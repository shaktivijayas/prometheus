from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def shorten(url):
    return client.post("/shorten", json={"url": url}).json()["code"]


def test_shorten_returns_a_code():
    code = shorten("https://example.com/x")
    assert isinstance(code, str) and code


def test_redirects_with_307():
    code = shorten("https://example.com/a")
    assert client.get(f"/{code}", follow_redirects=False).status_code == 307


def test_redirects_to_the_original():
    code = shorten("https://example.com/b?q=1")
    assert client.get(f"/{code}", follow_redirects=False).headers["location"] == "https://example.com/b?q=1"


def test_two_urls_two_codes():
    c1, c2 = shorten("https://example.com/one"), shorten("https://example.com/two")
    assert c1 != c2
    assert client.get(f"/{c1}", follow_redirects=False).headers["location"] == "https://example.com/one"
    assert client.get(f"/{c2}", follow_redirects=False).headers["location"] == "https://example.com/two"


def test_unknown_code():
    assert client.get("/nope-missing", follow_redirects=False).status_code == 404
