"""Stage C harvest: only children's passing work becomes training data."""
import json
import shutil
import sys
from pathlib import Path

import pytest

from prometheus.forge import service
from prometheus.forge.llm import FakeLLM
from prometheus.forge.tuning import examples
from prometheus.forge.tuning.harvest import run_harvest
from tests.forge.test_team import kind_of, role_of

PY = Path(sys.executable)
SLUG = (Path(__file__).parent / "training_reference" / "slugify" / "slug.py").read_text(encoding="utf-8")
PLAN = "## Plan\n- slugify\n## Files\n- slug.py | backend | slugify\n- tests/test_slug.py | tester | tests\n"
TESTS = ("### FILE: tests/test_slug.py\n```python\nfrom slug import slugify\n\n"
         "def test_it():\n    assert slugify('A b') == 'a-b'\n```\n")


def slug_llm(good=True):
    code = SLUG if good else "def slugify(text):\n    return text\n"

    def script(system, messages):
        role, kind = role_of(system), kind_of(messages)
        if role == "planner":
            return PLAN
        if role in ("backend", "integrator") and kind in ("write", "fix", "final"):
            return f"### FILE: slug.py\n```python\n{code}```\n"
        if role == "tester":
            return TESTS
        if role == "reviewer":
            return "NO ISSUES"
        return "ok"
    return FakeLLM(script)


@pytest.fixture(autouse=True)
def _toolchain(monkeypatch):
    monkeypatch.setattr(service, "toolchain", lambda home=None: (PY, shutil.which("node")))


def _examples(home):
    p = home / "tuning" / "examples.jsonl"
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def test_only_passing_attempts_become_examples(tmp_path):
    run_harvest(slug_llm(good=False), tmp_path, attempts=1, tasks=["slugify"])
    assert _examples(tmp_path) == []
    out = run_harvest(slug_llm(good=True), tmp_path / "b", attempts=1, tasks=["slugify"])
    assert out["passed"] == 1 and out["kept"] > 0 and len(_examples(tmp_path / "b")) == out["kept"]


def test_examples_are_chat_triples_with_ids(tmp_path):
    run_harvest(slug_llm(), tmp_path, attempts=1, tasks=["slugify"])
    ex = _examples(tmp_path)
    e = ex[0]
    assert [m["role"] for m in e["messages"]] == ["system", "user", "assistant"]
    assert e["source"] == "train:slugify:0" and e["role"] and e["model"] and len(e["id"]) == 64
    assert len({x["id"] for x in ex}) == len(ex)


def test_reviewer_kept_only_when_no_issues():
    call = {"role": "reviewer", "kind": "review", "model": "m", "system": "s", "user": "u"}
    kept = examples.from_calls([{**call, "reply": "NO ISSUES"}, {**call, "reply": "ISSUE: a.py | wrong"}], "x")
    assert [k["messages"][2]["content"] for k in kept] == ["NO ISSUES"]


def test_append_skips_ids_already_present(tmp_path):
    p = tmp_path / "e.jsonl"
    ex = examples.from_calls([{"role": "backend", "kind": "write", "model": "m", "system": "s", "user": "u",
                               "reply": "r"}], "x")
    assert examples.append(p, ex) == 1 and examples.append(p, ex) == 0


def test_no_pass_gets_one_extra_large_attempt(tmp_path):
    out = run_harvest(slug_llm(good=False), tmp_path, attempts=2, tasks=["slugify"])
    assert out["attempts"] == 3 and out["passed"] == 0


def test_harvest_resume_does_not_duplicate(tmp_path, monkeypatch):
    real = service.run_task
    calls = []

    def stop_second(*a, **k):
        calls.append(1)
        if len(calls) == 2:
            raise KeyboardInterrupt
        return real(*a, **k)
    monkeypatch.setattr(service, "run_task", stop_second)
    with pytest.raises(KeyboardInterrupt):
        run_harvest(slug_llm(), tmp_path, attempts=2, tasks=["slugify"])
    first = _examples(tmp_path)
    assert first and json.loads((tmp_path / "tuning" / "harvest.json").read_text())["done"] == [["slugify", 0]]
    monkeypatch.setattr(service, "run_task", real)
    run_harvest(slug_llm(), tmp_path, attempts=2, tasks=["slugify"], resume=True)
    ids = [e["id"] for e in _examples(tmp_path)]
    assert len(ids) == len(set(ids)) > len(first) - 1
    assert json.loads((tmp_path / "tuning" / "harvest.json").read_text())["done"] == [["slugify", 0], ["slugify", 1]]


def test_harvest_refuses_practice_tasks(tmp_path):
    with pytest.raises(ValueError):
        run_harvest(slug_llm(), tmp_path, tasks=["wordcount"])


def _real(store, passed, total, rating, with_calls=True):
    from prometheus.forge.board import Board
    rec = store.new("a real task")
    rec.parts = {"runs_ok": True, "passed": passed, "total": total, "open_issues": 0, "seconds": 1.0}
    rec.rating, rec.status = rating, "done"
    board = Board("a real task")
    if with_calls:
        board.calls.append({"role": "backend", "kind": "write", "model": "m", "system": "s",
                            "user": f"u {rec.id}", "reply": "r"})
    store.save(rec, board)
    return rec.id


def test_passing_real_task_is_used(tmp_path):
    from prometheus.forge.store import TaskStore
    store = TaskStore(tmp_path)
    tid = _real(store, 2, 2, None)
    _real(store, 1, 2, None)  # some tests failed and no rating: not used
    _real(store, 0, 0, None)  # no tests at all: not used
    assert [e["source"] for e in examples.from_real_tasks(store)] == [f"real:{tid}"]


def test_thumbs_up_is_used_even_if_tests_failed(tmp_path):
    from prometheus.forge.store import TaskStore
    store = TaskStore(tmp_path)
    tid = _real(store, 0, 3, 1)
    assert [e["source"] for e in examples.from_real_tasks(store)] == [f"real:{tid}"]


def test_thumbs_down_is_never_used(tmp_path):
    from prometheus.forge.store import TaskStore
    store = TaskStore(tmp_path)
    _real(store, 3, 3, -1)
    assert examples.from_real_tasks(store) == []


def test_old_tasks_without_calls_are_skipped(tmp_path):
    from prometheus.forge.store import TaskStore
    store = TaskStore(tmp_path)
    _real(store, 2, 2, 1, with_calls=False)
    assert examples.from_real_tasks(store) == []
