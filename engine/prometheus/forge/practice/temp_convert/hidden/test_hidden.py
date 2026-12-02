import pytest
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def conv(value, f, t):
    return client.get("/convert", params={"value": value, "from": f, "to": t})


def test_c_to_f():
    r = conv(100, "C", "F")
    assert r.status_code == 200 and r.json()["result"] == pytest.approx(212)


def test_f_to_c():
    assert conv(32, "F", "C").json()["result"] == pytest.approx(0)


def test_k_to_c():
    assert conv(273.15, "K", "C").json()["result"] == pytest.approx(0)


def test_c_to_k():
    assert conv(0, "C", "K").json()["result"] == pytest.approx(273.15)


def test_f_to_k():
    assert conv(212, "F", "K").json()["result"] == pytest.approx(373.15)


def test_same_unit():
    assert conv(5, "C", "C").json()["result"] == pytest.approx(5)


def test_bad_from_unit():
    assert conv(1, "X", "C").status_code == 400


def test_bad_to_unit():
    assert conv(1, "C", "X").status_code == 400
