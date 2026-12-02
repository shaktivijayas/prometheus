from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_put_returns_shape():
    assert client.put("/kv/b", json={"value": [1, 2]}).json() == {"key": "b", "value": [1, 2]}


def test_get_after_put():
    client.put("/kv/obj", json={"value": {"x": 1}})
    assert client.get("/kv/obj").json() == {"key": "obj", "value": {"x": 1}}


def test_put_overwrites():
    client.put("/kv/n", json={"value": 1})
    client.put("/kv/n", json={"value": "two"})
    assert client.get("/kv/n").json()["value"] == "two"


def test_missing_is_404():
    assert client.get("/kv/never-set").status_code == 404


def test_keys_sorted():
    client.put("/kv/zz", json={"value": 0})
    client.put("/kv/aa", json={"value": 0})
    keys = client.get("/kv").json()
    assert keys == sorted(keys) and {"aa", "zz"} <= set(keys)


def test_delete_returns_204():
    client.put("/kv/del1", json={"value": 0})
    assert client.delete("/kv/del1").status_code == 204


def test_deleted_key_gone():
    client.put("/kv/del2", json={"value": 0})
    client.delete("/kv/del2")
    assert client.get("/kv/del2").status_code == 404 and "del2" not in client.get("/kv").json()


def test_delete_missing_is_404():
    assert client.delete("/kv/never-set-2").status_code == 404
