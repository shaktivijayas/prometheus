from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_vote_and_results():
    p = client.post("/polls", json={"question": "Tea?", "options": ["yes", "no"]}).json()
    client.post(f"/polls/{p['id']}/vote", json={"option": "yes"})
    client.post(f"/polls/{p['id']}/vote", json={"option": "yes"})
    assert client.get(f"/polls/{p['id']}").json()["results"] == {"yes": 2, "no": 0}
    assert client.post(f"/polls/{p['id']}/vote", json={"option": "maybe"}).status_code == 400
    assert client.get("/polls/999").status_code == 404
