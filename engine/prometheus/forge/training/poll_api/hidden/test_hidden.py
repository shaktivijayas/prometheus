from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def poll():
    return client.post("/polls", json={"question": "Tea?", "options": ["yes", "no"]})


def test_create_returns_201():
    r = poll()
    assert r.status_code == 201 and isinstance(r.json()["id"], int)


def test_new_poll_lists_every_option():
    p = poll().json()
    assert client.get(f"/polls/{p['id']}").json()["results"] == {"yes": 0, "no": 0}


def test_get_shape():
    p = poll().json()
    got = client.get(f"/polls/{p['id']}").json()
    assert got["id"] == p["id"] and got["question"] == "Tea?"


def test_votes_counted():
    p = poll().json()
    client.post(f"/polls/{p['id']}/vote", json={"option": "yes"})
    client.post(f"/polls/{p['id']}/vote", json={"option": "yes"})
    client.post(f"/polls/{p['id']}/vote", json={"option": "no"})
    assert client.get(f"/polls/{p['id']}").json()["results"] == {"yes": 2, "no": 1}


def test_bad_option_is_400():
    p = poll().json()
    assert client.post(f"/polls/{p['id']}/vote", json={"option": "maybe"}).status_code == 400


def test_polls_are_separate():
    a, b = poll().json(), poll().json()
    client.post(f"/polls/{a['id']}/vote", json={"option": "no"})
    assert client.get(f"/polls/{b['id']}").json()["results"] == {"yes": 0, "no": 0}


def test_unknown_poll_is_404():
    assert client.get("/polls/999999").status_code == 404
