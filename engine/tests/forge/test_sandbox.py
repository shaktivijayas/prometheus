import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from prometheus.forge.sandbox import check_runs, run, run_pytest

PY = Path(sys.executable)


def _alive(pid: int) -> bool:
    if sys.platform == "win32":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def test_run_timeout_kills_tree(tmp_path):
    pidfile = tmp_path / "child.pid"
    script = tmp_path / "parent.py"
    script.write_text(
        "import subprocess, sys, time\n"
        f"p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
        f"open(r'{pidfile}', 'w').write(str(p.pid))\n"
        "time.sleep(60)\n", encoding="utf-8")
    t0 = time.perf_counter()
    res = run([str(PY), str(script)], cwd=tmp_path, timeout=3)
    assert res.timed_out
    assert time.perf_counter() - t0 < 15
    time.sleep(1)
    assert not _alive(int(pidfile.read_text()))


def test_run_captures_output(tmp_path):
    res = run([str(PY), "-c", "print('hi')"], cwd=tmp_path, timeout=30)
    assert res.returncode == 0 and "hi" in res.stdout and not res.timed_out


def _project(tmp_path, files):
    for name, text in files.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return tmp_path


def test_run_pytest_counts(tmp_path):
    proj = _project(tmp_path, {"tests/test_a.py": "def test_1(): pass\ndef test_2(): pass\ndef test_3(): assert False\n"})
    rep = run_pytest(proj, PY, timeout=120)
    assert (rep.passed, rep.failed, rep.total) == (2, 1, 3)


def test_run_pytest_no_tests_total_zero(tmp_path):
    rep = run_pytest(_project(tmp_path, {"main.py": "x = 1\n"}), PY, timeout=120)
    assert rep.total == 0 and rep.passed == 0


def test_run_pytest_collection_error_counts_as_error(tmp_path):
    rep = run_pytest(_project(tmp_path, {"tests/test_b.py": "import nope_missing_module\n"}), PY, timeout=120)
    assert rep.passed == 0 and rep.errors >= 1 and rep.total >= 1


def test_check_runs_server_that_keeps_running_is_ok(tmp_path):
    proj = _project(tmp_path, {"app.py": "import time\nwhile True:\n    time.sleep(1)\n"})
    assert check_runs(proj, PY, node=None, start_seconds=3).ok


def test_check_runs_crash_is_not_ok(tmp_path):
    proj = _project(tmp_path, {"main.py": "raise RuntimeError('boom')\n"})
    rc = check_runs(proj, PY, node=None, start_seconds=3)
    assert not rc.ok and "Traceback" in rc.detail


def test_check_runs_syntax_error_is_not_ok(tmp_path):
    proj = _project(tmp_path, {"util.py": "def f(:\n"})
    assert not check_runs(proj, PY, node=None).ok


def test_check_runs_bad_html_or_empty_project(tmp_path):
    assert not check_runs(tmp_path, PY, node=None).ok  # nothing to run
    proj = _project(tmp_path, {"index.html": "<html><body><h1>ok</h1></body></html>"})
    assert check_runs(proj, PY, node=None).ok


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_check_runs_bad_js_fails_when_node_present(tmp_path):
    proj = _project(tmp_path, {"index.html": "<html></html>", "logic.js": "export function f( {\n"})
    assert not check_runs(proj, PY, node=shutil.which("node")).ok


WEB_TEST = '''from forge_web import js, page_ids

def test_page():
    assert {"time", "start"} <= page_ids()

def test_logic():
    assert js("format(1500)") == "25:00"
    assert js("tick({remaining: 3, running: true})") == {"remaining": 2, "running": True}
'''
LOGIC = '''export function format(s) { return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0"); }
export function tick(st) { return st.running ? {...st, remaining: st.remaining - 1} : st; }
'''


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_web_projects_get_the_forge_web_helper(tmp_path):
    proj = _project(tmp_path, {"index.html": '<p id="time"></p><button id="start">Go</button>', "logic.js": LOGIC,
                               "tests/test_web.py": WEB_TEST})
    rep = run_pytest(proj, Path(sys.executable))
    assert rep.passed == rep.total == 2, rep.output


def test_python_projects_do_not_get_the_helper(tmp_path):
    proj = _project(tmp_path, {"tests/test_a.py": "def test_1(): pass\n"})
    run_pytest(proj, Path(sys.executable))
    assert not (proj / "forge_web.py").exists()
