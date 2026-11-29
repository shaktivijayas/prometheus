"""Harvest: the team attempts each training task several times; calls from attempts that pass the hidden tests
become training examples. Practice-suite tasks are refused, so the evaluation stays clean."""
from __future__ import annotations

import json
import zlib
from pathlib import Path
from typing import Callable

import numpy as np

from .. import service
from ..llm import LLM
from ..plan import ROLES, TEMPS, TeamPlan, default_plan, random_plan
from ..practice_run import TRAINING_DIR, hidden_score, load_suite
from ..store import TaskStore
from . import examples, rounds

MODES = ("mixed", "teacher", "self")
DEFAULT_ATTEMPTS = {"mixed": 3, "teacher": 3, "self": 8}
SELF_KEEP = 3  # self mode: passing attempts kept per task, so easy tasks don't dominate the data


def _all_large(plan: TeamPlan) -> TeamPlan:
    return TeamPlan(plan.roles, {r: "large" for r in ROLES}, plan.rounds, plan.debate, dict(plan.temp)).validated()


def plan_for(text: str, name: str, i: int, attempts: int) -> TeamPlan:
    """Attempt 0: the default team; 1: the same team on the 7B model; 2..: random teams; the extra attempt
    (index == attempts, made only when nothing passed) is the default team on the 7B model again."""
    if i == 0:
        return default_plan(text)
    if i == 1 or i >= attempts:
        return _all_large(default_plan(text))
    return random_plan(np.random.default_rng(zlib.crc32(f"{name}:{i}".encode())))


def teacher_plan(text: str, i: int) -> TeamPlan:
    """Round 2 teacher data: the default team on the 7B model, every role at temperature index i."""
    p = default_plan(text)
    return TeamPlan(p.roles, {r: "large" for r in ROLES}, p.rounds, p.debate,
                    {r: i % len(TEMPS) for r in ROLES}).validated()


def self_plan(text: str, name: str, i: int, round_n: int) -> TeamPlan:
    """Self-improvement data: the default team on the latest tuned child, with seeded random temperatures."""
    p = default_plan(text)
    rng = np.random.default_rng(zlib.crc32(f"self:{round_n}:{name}:{i}".encode()))
    return TeamPlan(p.roles, {r: "tuned" for r in ROLES}, p.rounds, p.debate,
                    {r: int(rng.integers(len(TEMPS))) for r in ROLES}).validated()


def _select(tasks: list[str] | None):
    suite = load_suite(TRAINING_DIR)
    if tasks is None:
        return suite
    practice = {t.name for t in load_suite()}
    known = {t.name for t in suite}
    bad = [n for n in tasks if n in practice or n not in known]
    if bad:
        raise ValueError(f"not training tasks (practice tasks are never trained on): {', '.join(bad)}")
    return [t for t in suite if t.name in tasks]


def run_harvest(llm: LLM, home: Path, attempts: int | None = None, resume: bool = False,
                tasks: list[str] | None = None, progress: Callable[[str, int, dict], None] = lambda *a: None,
                mode: str = "mixed") -> dict:
    """mode: mixed (default, small, 7B and random teams), teacher (the default team on 7B at three temperatures) or
    self (the default team on the latest tuned child, at most SELF_KEEP passes kept per task)."""
    if mode not in MODES:
        raise ValueError(f"unknown harvest mode {mode!r} (use one of {', '.join(MODES)})")
    attempts = DEFAULT_ATTEMPTS[mode] if attempts is None else attempts
    home = Path(home)
    d = home / "tuning"
    d.mkdir(parents=True, exist_ok=True)
    last = rounds.latest(home)
    round_n = last["round"] if last else 0
    name = {"mixed": "harvest.json", "teacher": "harvest-teacher.json", "self": f"harvest-self-r{round_n}.json"}[mode]
    prefix = {"mixed": "train", "teacher": "teacher", "self": f"self:r{round_n}"}[mode]
    state_path, ex_path = d / name, d / "examples.jsonl"
    state = {"done": [], "passed": [], "kept": 0}
    if resume and state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
    done = {tuple(x) for x in state["done"]}
    store = TaskStore(d / "harvest_work")
    python, node = service.toolchain(home)
    ran = passed = 0
    for task in _select(tasks):
        i = 0
        while i < attempts or (mode == "mixed" and i == attempts
                               and not any(p[0] == task.name for p in state["passed"])):
            if mode == "self" and sum(p[0] == task.name for p in state["passed"]) >= SELF_KEEP:
                break
            if (task.name, i) not in done:
                plan = {"mixed": lambda: plan_for(task.text, task.name, i, attempts),
                        "teacher": lambda: teacher_plan(task.text, i),
                        "self": lambda: self_plan(task.text, task.name, i, round_n)}[mode]()
                rec = service.run_task(task.text, store, llm, lambda text, p=plan: (p, {"reason": "harvest"}),
                                       learn=False)
                res = hidden_score(store.project_dir(rec.id), task, python, node)
                ran += 1
                if res["total"] > 0 and res["rate"] == 1.0:
                    passed += 1
                    board = store.board(rec.id) or {}
                    state["kept"] += examples.append(ex_path, examples.from_calls(board.get("calls", []),
                                                                                  f"{prefix}:{task.name}:{i}"))
                    state["passed"].append([task.name, i])
                state["done"].append([task.name, i])
                done.add((task.name, i))
                state_path.write_text(json.dumps(state), encoding="utf-8")
                progress(task.name, i, res)
            i += 1
    return {"attempts": ran, "passed": passed, "kept": state["kept"]}
