import json

import pytest

from prometheus.forge.board import Board
from prometheus.forge.store import TaskStore


def test_store_ids_increment_and_roundtrip(tmp_path):
    store = TaskStore(tmp_path)
    a, b = store.new("first"), store.new("second")
    assert (a.id, b.id) == ("T0001", "T0002")
    a.parts = {"runs_ok": True, "passed": 1, "total": 1, "open_issues": 0, "seconds": 10.0}
    a.score, a.status = 0.99, "done"
    store.save(a, Board(task="first"))
    again = TaskStore(tmp_path).get("T0001")
    assert again.text == "first" and again.score == 0.99 and again.status == "done"
    assert json.loads((tmp_path / "tasks" / "T0001" / "board.json").read_text())["task"] == "first"
    assert [r.id for r in store.all()] == ["T0001", "T0002"]
    assert TaskStore(tmp_path).new("third").id == "T0003"


def test_rate_recomputes_score(tmp_path):
    store = TaskStore(tmp_path)
    rec = store.new("x")
    rec.parts = {"runs_ok": True, "passed": 1, "total": 1, "open_issues": 0, "seconds": 0.0}
    rec.score = 1.0
    store.save(rec)
    rated = store.rate("T0001", -1)
    assert rated.rating == -1 and rated.score == pytest.approx(0.5)
    assert store.get("T0001").score == pytest.approx(0.5)


def test_rate_rejects_bad_values_and_unknown_ids(tmp_path):
    store = TaskStore(tmp_path)
    store.new("x")
    with pytest.raises(ValueError):
        store.rate("T0001", 0)
    with pytest.raises(KeyError):
        store.get("T9999")
