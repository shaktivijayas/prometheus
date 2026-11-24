import json
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from prometheus.forge import service
from prometheus.forge.llm import FakeLLM, ForgeSetupError
from prometheus.forge.server import make_server
from tests.forge.test_team import kind_of, make_llm, role_of


@pytest.fixture
def started(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "toolchain", lambda home=None: (Path(sys.executable), None))
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html>lab</html>", encoding="utf-8")
    data = tmp_path / "data"
    data.mkdir()
    (data / "index.json").write_text("{}", encoding="utf-8")
    servers = []

    def start(llm_factory=make_llm, health=lambda: None):
        srv = make_server(tmp_path / "home", dist, data, llm_factory, port=0, health_check=health)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}", srv

    yield start
    for s in servers:
        s.shutdown()
        s.server_close()


def call(url, method="GET", body=None, raw=None):
    data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def wait_done(base, ids, timeout=120):
    t0 = time.time()
    while time.time() - t0 < timeout:
        recs = [json.loads(call(f"{base}/api/forge/tasks/{i}")[1])["record"] for i in ids]
        if all(r["status"] in ("done", "failed") for r in recs):
            return recs
        time.sleep(0.2)
    raise AssertionError("tasks did not finish")


def test_binds_localhost_only(started):
    _, srv = started()
    assert srv.server_address[0] == "127.0.0.1"


def test_serves_dashboard_and_data(started):
    base, _ = started()
    assert call(base + "/") == (200, b"<html>lab</html>")
    assert call(base + "/data/index.json") == (200, b"{}")
    assert call(base + "/data/../../secret")[0] == 404


def test_health_reports_ollama_problem(started):
    def broken():
        raise ForgeSetupError("cannot reach Ollama; start it: `ollama serve`")
    base, _ = started(health=broken)
    status, body = call(base + "/api/health")
    h = json.loads(body)
    assert status == 200 and "ollama serve" in h["ollama"] and h["queue"] == 0


def test_two_submissions_run_one_at_a_time(started):
    spans = {}

    def factory():
        inner = make_llm()

        def script(system, messages):
            text = messages[-1]["content"]
            task = text.split("Task:\n", 1)[1].split("\n", 1)[0] if "Task:\n" in text else None
            if role_of(system) == "planner" and kind_of(messages) == "plan":
                spans.setdefault(task, [time.time(), None])
                time.sleep(0.3)
            out = inner.script(system, messages)
            if role_of(system) == "integrator" and kind_of(messages) == "final":
                for k, v in spans.items():
                    if v[1] is None:
                        v[1] = time.time()
            return out
        return FakeLLM(script)

    base, _ = started(llm_factory=factory)
    a = json.loads(call(base + "/api/forge", "POST", {"text": "first add"})[1])
    b = json.loads(call(base + "/api/forge", "POST", {"text": "second add"})[1])
    assert b["position"] >= 1
    recs = wait_done(base, [a["id"], b["id"]])
    assert [r["status"] for r in recs] == ["done", "done"]
    (s1, e1), (s2, e2) = sorted(spans.values())
    assert e1 <= s2  # never overlapping: one GPU, one task at a time


def test_task_detail_has_board_and_events(started):
    base, _ = started()
    tid = json.loads(call(base + "/api/forge", "POST", {"text": "add two numbers"})[1])["id"]
    wait_done(base, [tid])
    detail = json.loads(call(f"{base}/api/forge/tasks/{tid}")[1])
    assert detail["board"]["files"]["calc.py"]
    assert [e["kind"] for e in detail["events"]][0] == "plan"
    listing = json.loads(call(base + "/api/forge/tasks")[1])
    assert listing[0]["id"] == tid


def test_rate_endpoint_updates_score(started):
    base, _ = started()
    tid = json.loads(call(base + "/api/forge", "POST", {"text": "add two numbers"})[1])["id"]
    before = wait_done(base, [tid])[0]["score"]
    status, body = call(f"{base}/api/forge/tasks/{tid}/rate", "POST", {"rating": -1})
    assert status == 200 and json.loads(body)["rating"] == -1 and json.loads(body)["score"] < before
    assert call(f"{base}/api/forge/tasks/{tid}/rate", "POST", {"rating": 5})[0] == 400


def test_creator_endpoint(started):
    base, _ = started()
    tid = json.loads(call(base + "/api/forge", "POST", {"text": "add two numbers"})[1])["id"]
    wait_done(base, [tid])
    c = json.loads(call(base + "/api/forge/creator")[1])
    assert c["n_experiences"] == 1 and c["version"] == 1
    assert c["history"][0]["task"] == tid and c["history"][0]["actual"] is not None


def test_rejects_large_body_bad_input_and_unknown_id(started):
    base, _ = started()
    assert call(base + "/api/forge", "POST", raw=b"x" * 70_000)[0] == 413
    assert call(base + "/api/forge", "POST", {"text": "  "})[0] == 400
    assert call(base + "/api/forge/tasks/T9999")[0] == 404
    assert call(base + "/api/forge/practice")[0] == 404
