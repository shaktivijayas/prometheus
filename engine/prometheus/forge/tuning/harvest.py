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
from ..plan import ROLES, TeamPlan, default_plan, random_plan
from ..practice_run import TRAINING_DIR, hidden_score, load_suite
from ..store import TaskStore
from . import examples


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


def run_harvest(llm: LLM, home: Path, attempts: int = 3, resume: bool = False, tasks: list[str] | None = None,
                progress: Callable[[str, int, dict], None] = lambda *a: None) -> dict:
    home = Path(home)
    d = home / "tuning"
    d.mkdir(parents=True, exist_ok=True)
    state_path, ex_path = d / "harvest.json", d / "examples.jsonl"
    state = {"done": [], "passed": [], "kept": 0}
    if resume and state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
    done = {tuple(x) for x in state["done"]}
    store = TaskStore(d / "harvest_work")
    python, node = service.toolchain(home)
    ran = passed = 0
    for task in _select(tasks):
        i = 0
        while i < attempts or (i == attempts and not any(p[0] == task.name for p in state["passed"])):
            if (task.name, i) not in done:
                plan = plan_for(task.text, task.name, i, attempts)
                rec = service.run_task(task.text, store, llm, lambda text, p=plan: (p, {"reason": "harvest"}),
                                       learn=False)
                res = hidden_score(store.project_dir(rec.id), task, python, node)
                ran += 1
                if res["total"] > 0 and res["rate"] == 1.0:
                    passed += 1
                    board = store.board(rec.id) or {}
                    state["kept"] += examples.append(ex_path, examples.from_calls(board.get("calls", []),
                                                                                  f"train:{task.name}:{i}"))
                    state["passed"].append([task.name, i])
                state["done"].append([task.name, i])
                done.add((task.name, i))
                state_path.write_text(json.dumps(state), encoding="utf-8")
                progress(task.name, i, res)
            i += 1
    return {"attempts": ran, "passed": passed, "kept": state["kept"]}
