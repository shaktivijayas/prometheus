"""What each child is told, and how its replies are read."""
from __future__ import annotations

import re

COMMON = ("You are part of a small software team that builds one project together. Be concrete and brief. "
          "Write complete, working code: never placeholders, '...', or 'TODO'.")

FILE_FORMAT = ("Return every file you create or change, complete, one block per file, exactly like this:\n"
               "### FILE: relative/path.ext\n```lang\n<full file content>\n```\n"
               "Use relative paths inside the project only.")

ROLE_PROMPTS = {
    "planner": (
        "You are the planner. Turn the task into a short plan and a file list. Reply with exactly two sections:\n"
        "## Plan\n<3 to 8 short steps>\n## Files\n- <relative path> | <role> | <purpose>\n"
        "Use only the roles listed in the message. Choose the fewest files that do the job. Put tests under tests/ "
        "owned by tester. Use Python unless the task asks for something else; web pages use plain HTML, CSS and "
        "JavaScript ES modules: index.html plus logic.js (pure exported functions, no DOM) plus a small main.js that "
        "wires the page to them; no Python server for a page. If the task names files, functions or element ids, "
        "keep those names exactly."),
    "architect": (
        "You are the architect. You own the project's structure: module boundaries, shared data shapes, config. "
        "When critiquing a plan, point out missing files, wrong boundaries or mismatched names, in at most 6 lines. "
        "When writing, write the shared modules assigned to you. " + FILE_FORMAT),
    "frontend": (
        "You are the frontend developer: HTML, CSS and browser JavaScript. Use plain HTML/CSS/JS unless the task says "
        "otherwise. Put the logic in logic.js as pure exported functions (`export function`) that take values and "
        "return values: no document, window, timers or DOM elements in logic.js. main.js imports them and wires the "
        "page (buttons, timers, display). index.html loads main.js with <script type=\"module\" src=\"main.js\">. "
        "Use the exact element ids the task asks for. " + FILE_FORMAT),
    "backend": (
        "You are the backend developer: Python logic, data handling and APIs (FastAPI for web APIs, "
        "scikit-learn/numpy for machine learning). Use the exact file, function and endpoint names the task asks "
        "for. Functions take plain Python lists and numbers; with numpy, convert inputs first with np.asarray and "
        "return plain Python values. " + FILE_FORMAT),
    "tester": (
        "You are the tester. Write pytest tests under tests/ that check what the task asks for, through the "
        "project's public functions or endpoints. Import project modules by file name (the project folder is on "
        "the import path). For FastAPI apps use fastapi.testclient.TestClient. Test only required behaviour, a few "
        "clear tests per feature. Call functions with the input types the task describes: plain Python lists, dicts, "
        "numbers and strings unless the task names another type. Never wrap inputs in np.array or other library "
        "types yourself; users will pass plain Python values, so the code must accept them.\n"
        "For a web page, never import .js or .html files in Python and never start a server. Use the forge_web helper "
        "the harness provides, exactly like this:\n"
        "from forge_web import js, page_ids\n\n"
        "def test_page_has_controls():\n    assert {\"start\", \"reset\"} <= page_ids()\n\n"
        "def test_format():\n    assert js(\"format(1500)\") == \"25:00\"\n\n"
        "js(expr) runs a JavaScript expression with every function exported by logic.js in scope and returns the "
        "result as Python data. Test only pure functions exported by logic.js. " + FILE_FORMAT),
    "reviewer": (
        "You are the reviewer. Read the code and the test results and list concrete problems that make the project "
        "wrong, broken, or different from the task. Write one problem per line, exactly:\n"
        "ISSUE: <file> | <what is wrong and how to fix it>\n"
        "At most 8 issues, most important first. Ignore style. If nothing is wrong, reply exactly: NO ISSUES"),
    "integrator": (
        "You are the integrator. Make all the pieces work as one project: fix mismatched names and imports, write "
        "any file that is missing, and add README.md explaining how to run it. Change only what is needed. "
        + FILE_FORMAT),
}


def system_prompt(role: str) -> str:
    return f"{ROLE_PROMPTS[role]}\n\n{COMMON}"


_ASSIGN = re.compile(r"^\s*[-*]\s*`?(?P<path>[^|`]+?)`?\s*\|\s*`?(?P<role>[A-Za-z]+)`?\s*(\|.*)?$")
_ISSUE = re.compile(r"^\s*ISSUE:\s*(?P<file>[^|]*?)\s*\|\s*(?P<text>.+?)\s*$")


def parse_assignments(plan_text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    in_files = False
    for line in plan_text.splitlines():
        if re.match(r"^\s*#{1,4}\s*Files", line, re.I):
            in_files = True
            continue
        if re.match(r"^\s*#{1,4}\s", line):
            in_files = False
            continue
        if in_files:
            m = _ASSIGN.match(line)
            if m:
                out[m.group("path").strip()] = m.group("role").strip().lower()
    return out


def parse_issues(text: str) -> list[tuple[str, str]]:
    issues = []
    for line in text.splitlines():
        m = _ISSUE.match(line)
        if m:
            issues.append((m.group("file").strip().strip("`"), m.group("text")))
    return issues[:8]


_NAMED = re.compile(r"`([\w./-]+\.[A-Za-z0-9]+)`")


def named_files(task: str) -> set[str]:
    """File paths the task names in backticks, e.g. `wordcount.py` or `js/logic.js`."""
    return {m.strip("./") for m in _NAMED.findall(task) if "/" in m or not m.startswith(".")}


def anchor_path(path: str, named: set[str]) -> str:
    """Move a nested copy of a file the task names (wordcount/wordcount.py) to the path the task names.

    Small models often nest modules in a folder, and then the task's own imports and tests cannot find them.
    Test files stay where the tester put them.
    """
    p = path.replace("\\", "/").strip()
    if p in named or p.startswith("tests/") or p.rsplit("/", 1)[-1].startswith("test_"):
        return p
    matches = [n for n in named if p.endswith("/" + n)]
    return matches[0] if len(matches) == 1 else p


_PLACEHOLDER = re.compile(r"^(relative/path/to/|relative/path/|path/to/|relative/)")


def strip_placeholder(path: str) -> str:
    """Small models copy the format example's path literally ("relative/path/to/x.js"); keep only the real part."""
    return _PLACEHOLDER.sub("", path.replace("\\", "/"), count=1)


def pytest_name(path: str) -> str:
    """tests/tipcalc.py -> tests/test_tipcalc.py, so pytest collects it. Other files are left alone.
    The name must also be importable: tests/test_index.html.py -> tests/test_index_html.py."""
    p = path.replace("\\", "/")
    folder, _, name = p.rpartition("/")
    if folder != "tests" or not name.endswith(".py") or name in ("conftest.py", "__init__.py"):
        return p
    stem = re.sub(r"\W", "_", name[:-3])
    if not (stem.startswith("test_") or stem.endswith("_test")):
        stem = f"test_{stem}"
    return f"{folder}/{stem}.py"
