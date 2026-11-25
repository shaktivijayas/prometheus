"""Running generated code safely-ish: only fixed harness commands, inside the project folder, with time limits.

Children never run commands they wrote. On timeout the whole process tree is killed.
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

from . import webhelper

MAX_OUTPUT = 20_000
SKIP_DIRS = {"__pycache__", ".pytest_cache", "node_modules", ".venv", "venv", ".git"}


@dataclass
class RunResult:
    returncode: int | None
    stdout: str
    stderr: str
    timed_out: bool
    seconds: float


@dataclass
class TestReport:
    passed: int
    failed: int
    errors: int
    total: int
    output: str

    def to_dict(self) -> dict:
        return {"passed": self.passed, "failed": self.failed, "errors": self.errors, "total": self.total,
                "output": self.output}


@dataclass
class RunCheck:
    ok: bool
    detail: str


def _kill_tree(proc: subprocess.Popen) -> None:
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
    try:
        proc.kill()
    except OSError:
        pass


def run(args: list[str], cwd: Path, timeout: float, env: dict[str, str] | None = None) -> RunResult:
    full_env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8", **(env or {})}
    kw: dict = {}
    if sys.platform == "win32":
        kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    t0 = time.perf_counter()
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(args, cwd=str(cwd), stdout=out, stderr=err, stdin=subprocess.DEVNULL,
                                env=full_env, **kw)
        timed_out = False
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc)
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        out.seek(0)
        err.seek(0)
        stdout = out.read().decode("utf-8", "replace")[-MAX_OUTPUT:]
        stderr = err.read().decode("utf-8", "replace")[-MAX_OUTPUT:]
    return RunResult(None if timed_out else proc.returncode, stdout, stderr, timed_out,
                     round(time.perf_counter() - t0, 3))


def run_pytest(project: Path, python: Path, timeout: float = 300, tests: Path | None = None) -> TestReport:
    project = Path(project)
    webhelper.install(project)
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "r.xml"
        args = [str(python), "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={xml}",
                "--rootdir", str(tests.parent if tests else project)]
        if tests is not None:
            args.append(str(tests))
        res = run(args, cwd=project, timeout=timeout, env={"PYTHONPATH": str(project)})
        output = (res.stdout + res.stderr)[-MAX_OUTPUT:]
        if res.timed_out:
            output = f"[tests timed out after {timeout:.0f}s]\n" + output
        if not xml.exists():
            return TestReport(0, 0, 0, 0, output)
        root = ET.parse(xml).getroot()
        suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
        total = sum(int(s.get("tests", 0)) for s in suites)
        failed = sum(int(s.get("failures", 0)) for s in suites)
        errors = sum(int(s.get("errors", 0)) for s in suites)
        skipped = sum(int(s.get("skipped", 0)) for s in suites)
        passed = max(total - failed - errors - skipped, 0)
        return TestReport(passed, failed, errors, total, output)


class _HTMLCheck(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = 0

    def handle_starttag(self, tag, attrs):
        self.tags += 1


def _files(project: Path, suffix: str) -> list[Path]:
    return sorted(p for p in project.rglob(f"*{suffix}") if not (SKIP_DIRS & set(p.relative_to(project).parts)))


def check_runs(project: Path, python: Path, node: str | None, start_seconds: float = 8) -> RunCheck:
    """Does the project run? Python compiles, an entry point starts, JS parses, index.html parses."""
    project = Path(project)
    py, js, html = _files(project, ".py"), _files(project, ".js"), project / "index.html"
    problems: list[str] = []
    if not py and not js and not html.exists():
        return RunCheck(False, "nothing to run: no Python, JavaScript or index.html")
    if py:
        code = "import py_compile, sys\nfor f in sys.argv[1:]:\n    py_compile.compile(f, doraise=True)\n"
        res = run([str(python), "-c", code, *map(str, py)], cwd=project, timeout=60)
        if res.returncode != 0:
            problems.append("Python does not compile:\n" + res.stderr[-2000:])
    entry = next((project / n for n in ("main.py", "app.py") if (project / n).exists()), None)
    if entry and not problems:
        res = run([str(python), entry.name], cwd=project, timeout=start_seconds, env={"PYTHONPATH": str(project)})
        if not res.timed_out and res.returncode != 0:
            problems.append(f"{entry.name} crashed on start:\n" + res.stderr[-2000:])
    if js and node:
        with tempfile.TemporaryDirectory() as tmp:
            for f in js:
                copy = Path(tmp) / (f.stem + ".mjs")
                shutil.copyfile(f, copy)
                res = run([node, "--check", str(copy)], cwd=project, timeout=30)
                if res.returncode != 0:
                    problems.append(f"{f.relative_to(project).as_posix()} has a syntax error:\n" + res.stderr[-1000:])
    if html.exists():
        checker = _HTMLCheck()
        try:
            checker.feed(html.read_text(encoding="utf-8", errors="replace"))
        except Exception as e:  # html.parser is lenient; any exception means it is unusable
            problems.append(f"index.html does not parse: {e}")
        if checker.tags == 0:
            problems.append("index.html has no HTML tags")
    return RunCheck(not problems, "\n\n".join(problems) or "runs")
