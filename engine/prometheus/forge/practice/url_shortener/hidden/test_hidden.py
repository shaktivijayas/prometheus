from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

    def test_shorten_and_redirect():
        code = client.post("/shorten", json={"url": "https://example.com/a"}).json()["code"]
        r = client.get(f"/{code}", follow_redirects=False)
        assert r.status_code == 307 and r.headers["location"] == "https://example.com/a"

    def test_unknown_code():
        assert client.get("/nope-missing", follow_redirects=False).status_code == 404
