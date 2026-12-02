"""A team run: plan -> (debate) -> write -> test -> (review -> fix -> test) x rounds -> integrate -> final review."""
from __future__ import annotations

import re
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import config
from .board import Board, Issue
from .fileblocks import parse_files, write_files
from .llm import LLM
from .plan import OPTIONAL, TEMPS, TeamPlan
from .roles import (anchor_path, named_files, parse_assignments, parse_issues, pytest_name, strip_placeholder,
                    system_prompt)
from .sandbox import RunCheck, TestReport, check_runs, run_pytest

CONTEXT_CHARS = 12000
# Repeated at the end of the tester's message: small testers copy the code they are shown (np.array inputs for
# array-only code), which hides the bug from their own tests while the hidden tests call with plain lists.
PLAIN_INPUTS = ("Call the functions with plain Python values (lists, dicts, numbers, strings) as the task describes, "
                "even if the code above uses numpy. Never wrap test inputs in np.array.")
# Repeated at the end of every write/fix message to a Python coder: tuned children wrote numpy code that assumed
# array input (points.shape) and crashed on the plain lists callers and hidden tests pass.
ACCEPT_PLAIN = ("Functions must accept plain Python values: callers pass lists, not numpy arrays. If you use numpy, "
                "convert inputs first (points = np.asarray(points, dtype=float)) and return plain Python values "
                "(.tolist(), int(), float()).")
PY_CODERS = ("backend", "integrator", "architect")


def _coder_note(role: str) -> str:
    return f"{ACCEPT_PLAIN}\n" if role in PY_CODERS else ""


@dataclass
class TeamResult:
    board: Board
    run_check: RunCheck
    tests: TestReport
    open_issues: int
    seconds: float
    calls: int


NON_CODING = {"planner", "tester", "reviewer"}  # they plan, test or review; code assigned to them goes to the integrator


def broken_test_files(output: str) -> list[tuple[str, str]]:
    """Test files pytest could not even load (bad imports, syntax), as issues with the error that stopped them."""
    issues = []
    output = output.replace("\r\n", "\n")
    for m in re.finditer(r"_+ ERROR collecting (\S+\.py) _+\n(.*?)(?=\n_{5,} |\n={5,} |\Z)", output, re.S):
        path = m.group(1).replace("\\", "/")
        err = [ln for ln in m.group(2).splitlines() if ln.startswith("E ")][-3:]
        issues.append((path, "pytest cannot load this file: " + " ".join(e[1:].strip() for e in err)
                       + ". Import only modules that exist in the project; for web pages use "
                       "`from forge_web import js, page_ids`."))
    return issues


_PAGE_APIS = re.compile(r"\b(document|window|setInterval|setTimeout|addEventListener|alert)\b")


def page_logic_issues(project: Path) -> list[tuple[str, str]]:
    """A web page's logic.js must be pure exported functions, or neither the tests nor forge_web can reach it."""
    logic = Path(project) / "logic.js"
    if not (Path(project) / "index.html").exists() or not logic.exists():
        return []
    code = logic.read_text(encoding="utf-8", errors="replace")
    problems = []
    if not re.search(r"^\s*export\s", code, re.M):
        problems.append("logic.js exports nothing, so nothing can import or test it: write `export function ...`")
    used = sorted(set(_PAGE_APIS.findall(code)))
    if used:
        problems.append(f"logic.js uses {', '.join(used)}; move all page and timer code to main.js and keep logic.js "
                        "to pure functions that take values and return values")
    return [("logic.js", "; ".join(problems))] if problems else []


def _is_test(path: str) -> bool:
    return path.replace("\\", "/").startswith("tests/") or Path(path).name.startswith("test_")


class _Team:
    def __init__(self, task, plan, llm, project, python, node, on_event, model_tags):
        self.task, self.plan, self.llm = task, plan.validated(), llm
        self.project, self.python, self.node = Path(project), python, node
        self.on_event = on_event
        self.tags = model_tags or config.models()
        self.named = named_files(task)
        self.board = Board(task=task)
        self.calls = 0

    # ----- plumbing -------------------------------------------------------
    def ask(self, role: str, kind: str, body: str, max_tokens: int = 3000) -> str:
        self.calls += 1
        msg = f"KIND: {kind}\nTEAM: {', '.join(self.plan.roles)}\n\n{body}"
        system, model = system_prompt(role), self.tags[self.plan.model[role]]
        reply = self.llm.complete(system, [{"role": "user", "content": msg}], model=model,
                                  temperature=TEMPS[self.plan.temp[role]], max_tokens=max_tokens)
        self.board.calls.append({"role": role, "kind": kind, "model": model, "system": system, "user": msg,
                                 "reply": reply})
        return reply

    def log(self, round_, role, kind, content, **extra) -> None:
        self.on_event(self.board.add_log(round_, role, kind, content, **extra))

    def write(self, role: str, reply: str) -> list[str]:
        files = {self.place(p): c for p, c in parse_files(reply).items()}
        written = write_files(self.project, files)
        for rel in written:
            self.board.files[rel] = (self.project / rel).read_text(encoding="utf-8")
            self.board.owners[rel] = role
        return written

    def assign(self, plan_text: str) -> dict[str, str]:
        return {self.place(p): r for p, r in parse_assignments(plan_text).items()}

    def place(self, path: str) -> str:
        """Where a file the team names really goes: the task's own path, and a name pytest will collect."""
        return pytest_name(anchor_path(strip_placeholder(path), self.named))

    def coder(self, role: str | None) -> str:
        return role if role in self.plan.roles and role not in NON_CODING else "integrator"

    def owner_of(self, path: str) -> str:
        if not path:
            return ""
        if _is_test(path):
            return "tester"
        return self.coder(self.board.owners.get(path) or self.board.assignments.get(path))

    def code_owners(self) -> list[str]:
        owners = {r for p, r in self.board.owners.items() if not _is_test(p) and r in self.plan.roles
                  and r not in NON_CODING}
        return sorted(owners) or ["integrator"]

    def run_tests(self, round_) -> TestReport:
        rep = run_pytest(self.project, self.python)
        self.board.tests = rep
        self.log(round_, "harness", "tests", rep.output[-4000:], passed=rep.passed, total=rep.total)
        return rep

    # ----- steps ----------------------------------------------------------
    def make_plan(self) -> None:
        reply = self.ask("planner", "plan", f"Task:\n{self.task}\n\nWrite the plan and file list.")
        self.board.plan_text = reply
        self.board.assignments = self.assign(reply)
        self.log(0, "planner", "plan", reply)
        if self.plan.debate:
            critiques = []
            for role in (r for r in self.plan.roles if r in OPTIONAL):
                c = self.ask(role, "critique", f"{self.board.context(CONTEXT_CHARS)}\n\nCritique this plan from your "
                                               "role's point of view in at most 6 lines. Say what to change.", 600)
                critiques.append(f"{role}: {c}")
                self.log(0, role, "debate", c)
            revised = self.ask("planner", "revise", f"{self.board.context(CONTEXT_CHARS)}\n\nCritiques:\n"
                               + "\n".join(critiques) + "\n\nRewrite the plan and file list, taking the useful "
                               "critiques into account. Same two sections.")
            self.board.plan_text = revised
            self.board.assignments = self.assign(revised) or self.board.assignments
            self.log(0, "planner", "debate", revised)

    def write_code(self) -> None:
        jobs: dict[str, list[str]] = defaultdict(list)
        for path, role in self.board.assignments.items():
            if _is_test(path):
                continue
            jobs[self.coder(role)].append(path)
        if not jobs:
            jobs["integrator"] = []
        for role, paths in jobs.items():
            want = ("Write these files: " + ", ".join(paths)) if paths else "Write all the files the project needs."
            reply = self.ask(role, "write", f"{self.board.context(CONTEXT_CHARS)}\n\n{_coder_note(role)}{want}")
            written = self.write(role, reply)
            self.log(0, role, "write", reply, files=written)
        reply = self.ask("tester", "tests", f"{self.board.context(CONTEXT_CHARS)}\n\n{PLAIN_INPUTS}\nWrite the tests.")
        self.log(0, "tester", "write", reply, files=self.write("tester", reply))
        if run_pytest(self.project, self.python).total == 0:
            reply = self.ask("tester", "retry", f"{self.board.context(CONTEXT_CHARS)}\n\npytest found NO tests. Only "
                             "Python files named tests/test_*.py with functions named test_* are run; JavaScript test "
                             "files (Jest, Mocha) are ignored. Rewrite the tests as pytest files. For web pages use "
                             "`from forge_web import js, page_ids` as your instructions show.")
            self.log(0, "tester", "retry", reply, files=self.write("tester", reply))

    def review(self, round_) -> list[tuple[str, str]]:
        rep = self.board.tests
        unloadable = broken_test_files(rep.output)  # the tester's own mistakes: they go to the tester, not the coders
        structural = page_logic_issues(self.project)  # checked by the harness, so a small reviewer can't miss it
        if "reviewer" in self.plan.roles:
            reply = self.ask("reviewer", "review", f"{self.board.context(CONTEXT_CHARS)}\n\nTEST RESULTS: "
                             f"{rep.passed}/{rep.total} passed\n{rep.output[-3000:]}\n\nReview the project.", 1200)
            issues = unloadable + structural + parse_issues(reply)
            if rep.total == 0 and not unloadable:  # the reviewer may not notice; the tester must hear it
                issues.insert(0, ("tests/", "pytest found no tests: write Python files tests/test_*.py"))
            self.log(round_, "reviewer", "review", reply, issues=len(issues))
        else:
            issues = unloadable + structural
            if rep.failed or (rep.total == 0 and not unloadable):
                issues.append(("", "the tests fail or did not run:\n" + rep.output[-2500:]))
            self.log(round_, "harness", "review", f"{len(issues)} issue(s) from the test results", issues=len(issues))
        self.board.issues = [Issue(i + 1, "reviewer" if "reviewer" in self.plan.roles else "harness", f, t)
                             for i, (f, t) in enumerate(issues)]
        return issues

    def fix(self, round_, issues) -> None:
        by_owner: dict[str, list[str]] = defaultdict(list)
        for f, text in issues:
            for owner in ([self.owner_of(f)] if f else self.code_owners()):
                by_owner[owner].append(f"- {f or '(project)'}: {text}")
        for role, lines in by_owner.items():
            reply = self.ask(role, "fix", f"{self.board.context(CONTEXT_CHARS)}\n\nISSUES TO FIX:\n" + "\n".join(lines)
                             + f"\n\n{_coder_note(role)}Return the complete corrected files.")
            self.log(round_, role, "fix", reply, files=self.write(role, reply))

    def finish(self) -> tuple[RunCheck, TestReport]:
        reply = self.ask("integrator", "final", f"{self.board.context(CONTEXT_CHARS)}\n\nMake it one working project: "
                         "fix mismatched names or imports, add anything missing, and write README.md.")
        written = self.write("integrator", reply)
        rc = check_runs(self.project, self.python, self.node)
        rep = run_pytest(self.project, self.python)
        self.board.tests = rep
        self.log("final", "integrator", "final", reply, files=written, runs=rc.ok, run_detail=rc.detail[-2000:],
                 passed=rep.passed, total=rep.total)
        return rc, rep


def run_team(task: str, plan: TeamPlan, llm: LLM, project: Path, python: Path, node: str | None,
             on_event: Callable[[dict], None] = lambda e: None, model_tags: dict[str, str] | None = None) -> TeamResult:
    t0 = time.perf_counter()
    Path(project).mkdir(parents=True, exist_ok=True)
    team = _Team(task, plan, llm, project, python, node, on_event, model_tags)
    team.make_plan()
    team.write_code()
    team.run_tests(0)
    for r in range(1, team.plan.rounds + 1):
        issues = team.review(r)
        if not issues:
            break
        team.fix(r, issues)
        team.run_tests(r)
    rc, rep = team.finish()
    if "reviewer" in team.plan.roles:
        open_issues = len(team.review("final"))
    else:
        open_issues = rep.failed + rep.errors + len(page_logic_issues(project)) + (rep.total == 0)
    return TeamResult(team.board, rc, rep, open_issues, round(time.perf_counter() - t0, 3), team.calls)
