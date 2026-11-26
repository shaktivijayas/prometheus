"""The Stage C training suite: same format as practice, never overlapping it."""
import ast
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

import pytest

from prometheus.forge import config
from prometheus.forge.practice_run import TRAINING_DIR, hidden_score, load_suite

RUNTIME = config.runtime_python()
PY = RUNTIME if RUNTIME.exists() else Path(sys.executable)  # the venv generated projects really run in
NODE = shutil.which("node")
REFERENCE = Path(__file__).parent / "training_reference"
TRAINING = load_suite(TRAINING_DIR) if (TRAINING_DIR / "suite.json").exists() else []
NAMES = [t.name for t in TRAINING]


PAGE_NOTE = "Use plain HTML, CSS and JavaScript."  # the standard closing note every page task shares


def _words(text):
    """The task's own words: the standard page note, identical in both suites, is not task content."""
    return set(re.findall(r"[a-z]+", text.split(PAGE_NOTE)[0].lower()))


def test_training_suite_has_60_tasks_12_per_kind():
    assert len(TRAINING) == 60
    assert Counter(t.kind for t in TRAINING) == {"script": 12, "backend": 12, "ai": 12, "web": 12, "app": 12}
    for t in TRAINING:
        assert list(t.hidden_dir.glob("test_*.py")), t.name
        for f in t.hidden_dir.glob("*.py"):
            ast.parse(f.read_text(encoding="utf-8"), filename=str(f))
        assert (REFERENCE / t.name).is_dir(), t.name


def test_training_and_practice_are_disjoint():
    practice = load_suite()
    assert not {t.name for t in practice} & set(NAMES)
    for t in TRAINING:
        for p in practice:
            a, b = _words(t.text), _words(p.text)
            assert len(a & b) / len(a | b) < 0.6, (t.name, p.name)


def _skip_without_tools(task):
    if task.kind == "backend" and PY == Path(sys.executable):
        pytest.importorskip("fastapi")
        pytest.importorskip("httpx")
    if task.kind == "ai" and PY == Path(sys.executable):
        pytest.importorskip("sklearn")
    if task.kind in ("web", "app") and NODE is None:
        pytest.skip("node not installed")


@pytest.mark.parametrize("name", NAMES)
def test_hidden_tests_pass_on_reference(name, tmp_path):
    task = next(t for t in TRAINING if t.name == name)
    _skip_without_tools(task)
    project = tmp_path / "project"
    shutil.copytree(REFERENCE / name, project)
    res = hidden_score(project, task, PY, NODE)
    assert res["total"] > 0 and res["rate"] == 1.0, res


@pytest.mark.parametrize("name", NAMES)
def test_hidden_tests_fail_on_empty_project(name, tmp_path):
    task = next(t for t in TRAINING if t.name == name)
    (tmp_path / "p").mkdir()
    assert hidden_score(tmp_path / "p", task, PY, NODE)["rate"] == 0.0
