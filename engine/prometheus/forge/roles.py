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
        "JavaScript ES modules. If the task names files, functions or element ids, keep those names exactly."),
    "architect": (
        "You are the architect. You own the project's structure: module boundaries, shared data shapes, config. "
        "When critiquing a plan, point out missing files, wrong boundaries or mismatched names, in at most 6 lines. "
        "When writing, write the shared modules assigned to you. " + FILE_FORMAT),
    "frontend": (
        "You are the frontend developer: HTML, CSS and browser JavaScript. Use plain HTML/CSS/JS, with JavaScript "
        "logic in ES modules (`export function`) so it can be tested, unless the task says otherwise. Use the exact "
        "element ids the task asks for. " + FILE_FORMAT),
    "backend": (
        "You are the backend developer: Python logic, data handling and APIs (FastAPI for web APIs, "
        "scikit-learn/numpy for machine learning). Use the exact file, function and endpoint names the task asks "
        "for. " + FILE_FORMAT),
    "tester": (
        "You are the tester. Write pytest tests under tests/ that check what the task asks for, through the "
        "project's public functions or endpoints. Import project modules by file name (the project folder is on "
        "the import path). For FastAPI apps use fastapi.testclient.TestClient. Test only required behaviour, a few "
        "clear tests per feature. " + FILE_FORMAT),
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
