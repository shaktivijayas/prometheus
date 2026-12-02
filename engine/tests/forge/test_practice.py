import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

from prometheus.forge import service
from prometheus.forge.practice_run import hidden_score, load_suite, run_practice
from tests.forge.test_team import make_llm

PY = Path(sys.executable)
NODE = shutil.which("node")
REFERENCE = Path(__file__).parent / "reference"

INTERFACES = {
    "wordcount": ["wordcount.py", "count_words", "top_words"],
    "csv_summary": ["csv_summary.py", "summarize"],
    "rename_by_date": ["renamer.py", "new_name"],
    "json_merge": ["merge.py", "deep_merge"],
    "todo_api": ["app.py", "/todos"],
    "url_shortener": ["app.py", "/shorten"],
    "notes_search": ["app.py", "/notes"],
    "temp_convert": ["app.py", "/convert"],
    "spam_classifier": ["spam.py", "train", "predict"],
    "kmeans_helper": ["clusters.py", "cluster"],
    "chatbot_wrapper": ["bot.py", "reply", "client.complete"],
    "keyword_sentiment": ["sentiment.py", "score"],
    "counter_page": ["index.html", "logic.js", "#count", "#inc", "#dec", "step"],
    "todo_page": ["index.html", "logic.js", "#new", "#add", "#list", "addItem", "removeItem"],
    "calculator": ["index.html", "logic.js", "#display", "evaluate"],
    "unit_converter": ["index.html", "logic.js", "#value", "#from", "#to", "#result", "convert"],
    "pomodoro": ["index.html", "logic.js", "#time", "#start", "tick", "format"],
    "quiz": ["index.html", "logic.js", "#question", "grade"],
    "expense_tracker": ["index.html", "logic.js", "#amount", "#category", "total", "byCategory"],
    "markdown_preview": ["index.html", "logic.js", "render"],
}


def test_suite_has_20_tasks_4_per_kind():
    suite = load_suite()
    assert [t.name for t in suite] == list(INTERFACES)
    assert Counter(t.kind for t in suite) == {"script": 4, "backend": 4, "ai": 4, "web": 4, "app": 4}
    for t in suite:
        assert t.hidden_dir.is_dir() and list(t.hidden_dir.glob("test_*.py"))


def test_every_hidden_test_file_parses():
    import ast
    for t in load_suite():
        for f in t.hidden_dir.glob("*.py"):
            ast.parse(f.read_text(encoding="utf-8"), filename=str(f))  # SyntaxError fails the test


def test_every_task_states_its_interface():
    for t in load_suite():
        for needle in INTERFACES[t.name]:
            assert needle in t.text, (t.name, needle)


@pytest.mark.parametrize("name", list(INTERFACES))
def test_hidden_tests_pass_on_reference_solution(name, tmp_path):
    """Every hidden test can be passed: a plain solution that follows the task text passes all of them."""
    from tests.forge.test_training_suite import PY as RUN_PY, _skip_without_tools
    task = next(t for t in load_suite() if t.name == name)
    _skip_without_tools(task)
    project = tmp_path / "project"
    shutil.copytree(REFERENCE / name, project)
    res = hidden_score(project, task, RUN_PY, NODE)
    assert res["total"] >= 4 and res["rate"] == 1.0, res


def test_page_checks_match_the_node_script():
    import ast
    import re
    from prometheus.forge.practice_run import TRAINING_DIR
    for t in load_suite() + load_suite(TRAINING_DIR):
        mjs = t.hidden_dir / "logic_check.mjs"
        if not mjs.exists():
            continue
        tree = ast.parse((t.hidden_dir / "test_hidden.py").read_text(encoding="utf-8"))
        checks = next(ast.literal_eval(n.value) for n in tree.body
                      if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CHECKS")
        names = re.findall(r"^  (\w+): \(m\) =>", mjs.read_text(encoding="utf-8"), re.M)
        assert checks == names, t.name


def test_hidden_tests_fail_on_empty_project(tmp_path):
    task = next(t for t in load_suite() if t.name == "wordcount")
    (tmp_path / "p").mkdir()
    res = hidden_score(tmp_path / "p", task, PY, NODE)
    assert res["rate"] == 0.0 and not res["runs_ok"]


def test_hidden_tests_not_copied_into_project(tmp_path):
    task = next(t for t in load_suite() if t.name == "wordcount")
    project = tmp_path / "project"
    shutil.copytree(REFERENCE / "wordcount", project)
    before = sorted(p.name for p in project.rglob("*"))
    hidden_score(project, task, PY, NODE)
    after = sorted(p.name for p in project.rglob("*") if "__pycache__" not in p.parts)
    assert after == before


def test_run_practice_with_fake_llm_writes_results(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "toolchain", lambda home=None: (PY, NODE))
    out = run_practice(["default", "random"], [0], make_llm(), tmp_path, tasks=["wordcount", "json_merge"])
    saved = json.loads((tmp_path / "practice" / "latest.json").read_text())
    assert saved == out
    for arm in ("default", "random"):
        a = out["arms"][arm]
        assert a["n"] == 2 and np.isfinite(a["mean"]) and np.isfinite(a["std"])
    assert set(out["tasks"]) == {"wordcount", "json_merge"}
    assert not (tmp_path / "creator" / "experience.json").exists()  # practice never teaches the Creator


def test_practice_saves_after_each_build_and_resumes(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "toolchain", lambda home=None: (PY, NODE))
    calls = []
    real = service.run_task

    def counting(*a, **k):
        calls.append(a[0])
        if len(calls) == 2:
            raise KeyboardInterrupt  # stopped part-way, like the low-memory reaper
        return real(*a, **k)
    monkeypatch.setattr(service, "run_task", counting)
    with pytest.raises(KeyboardInterrupt):
        run_practice(["default"], [0], make_llm(), tmp_path, tasks=["wordcount", "json_merge"])
    partial = json.loads((tmp_path / "practice" / "partial.json").read_text())
    assert len(partial["rows"]) == 1

    calls.clear()
    monkeypatch.setattr(service, "run_task", real)
    out = run_practice(["default"], [0], make_llm(), tmp_path, tasks=["wordcount", "json_merge"], resume=True)
    assert out["arms"]["default"]["n"] == 2 and out["created"] == partial["created"]
    assert not (tmp_path / "practice" / "partial.json").exists()


def test_default_tuned_arm_uses_tuned_for_small_roles(tmp_path):
    from prometheus.forge import practice_run
    from prometheus.forge.plan import default_plan
    assert "default-tuned" in practice_run.ARMS
    text = "Build a counter web page: `index.html` shows the number in `#count`."
    plan, info = practice_run._chooser("default-tuned", tmp_path, make_llm(), 0)(text)
    assert plan.roles == default_plan(text).roles and set(plan.model.values()) == {"tuned"}


def test_default_large_arm_uses_large_for_every_role(tmp_path):
    from prometheus.forge import practice_run
    from prometheus.forge.plan import default_plan
    assert "default-large" in practice_run.ARMS
    text = "Write a Python CLI `wordcount.py` that counts words."
    plan, info = practice_run._chooser("default-large", tmp_path, make_llm(), 0)(text)
    assert plan.roles == default_plan(text).roles and set(plan.model.values()) == {"large"}
