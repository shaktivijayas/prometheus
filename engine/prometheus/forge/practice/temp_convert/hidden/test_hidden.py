import pytest

from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

    def test_c_to_f():
        r = client.get("/convert", params={"value": 100, "from": "C", "to": "F"})
        assert r.status_code == 200 and r.json()["result"] == pytest.approx(212)

    def test_k_to_c():
        assert client.get("/convert", params={"value": 273.15, "from": "K", "to": "C"}).json()["result"] == pytest.approx(0)

    def test_bad_unit():
        assert client.get("/convert", params={"value": 1, "from": "X", "to": "C"}).status_code == 400
