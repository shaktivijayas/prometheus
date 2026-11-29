"""The practice suite: fixed tasks with hidden tests, to measure honestly whether the Creator is improving.

Hidden tests live outside the project and are copied to a temp folder for each check, so the team never sees them.
Practice runs never teach the Creator (learn=False): they are evaluation only.
"""
from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np

from ..jsonutil import jsonable
from . import service
from .llm import LLM
from .plan import TeamPlan, default_plan
from .sandbox import check_runs, run_pytest
from .store import TaskStore

SUITE_DIR = Path(__file__).parent / "practice"
TRAINING_DIR = Path(__file__).parent / "training"  # Stage C: same format, never overlapping the practice suite
ARMS = ("creator", "default", "default-tuned", "default-large", "random")


@dataclass
class PracticeTask:
    name: str
    kind: str
    text: str
    hidden_dir: Path


def load_suite(suite_dir: Path = SUITE_DIR) -> list[PracticeTask]:
    entries = json.loads((suite_dir / "suite.json").read_text(encoding="utf-8"))
    return [PracticeTask(e["name"], e["kind"], (suite_dir / e["name"] / "task.md").read_text(encoding="utf-8"),
                         suite_dir / e["name"] / "hidden") for e in entries]


def hidden_score(project: Path, task: PracticeTask, python: Path, node: str | None) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        hidden = Path(tmp) / "hidden"
        shutil.copytree(task.hidden_dir, hidden)
        rep = run_pytest(project, python, timeout=300, tests=hidden)
    runs_ok = check_runs(project, python, node).ok
    rate = rep.passed / rep.total if rep.total else 0.0
    return {"passed": rep.passed, "total": rep.total, "rate": round(rate, 6), "runs_ok": runs_ok}


def _tuned(plan: TeamPlan) -> TeamPlan:
    """The same team with every small child swapped for the Stage C tuned child."""
    return TeamPlan(plan.roles, {r: "tuned" if m == "small" else m for r, m in plan.model.items()}, plan.rounds,
                    plan.debate, dict(plan.temp)).validated()


def _large(plan: TeamPlan) -> TeamPlan:
    """The same team with every role on the 7B model: the ceiling that distilling into the 1.5B child aims at."""
    return TeamPlan(plan.roles, {r: "large" for r in plan.model}, plan.rounds, plan.debate,
                    dict(plan.temp)).validated()


def _chooser(arm: str, home: Path, llm: LLM, seed: int):
    if arm == "default-large":
        return lambda text: (_large(default_plan(text)), {"reason": "default plan on the 7B model"})
    if arm == "default-tuned":
        return lambda text: (_tuned(default_plan(text)), {"reason": "default plan on the tuned child"})
    if arm == "creator":
        return service.creator_chooser(home, llm, explore=False, seed=seed)
    return service.make_chooser(arm, seed=seed)


def run_practice(arms: list[str], seeds: list[int], llm: LLM, home: Path, tasks: list[str] | None = None,
                 progress: Callable[[str, int, str, dict], None] = lambda *a: None, resume: bool = False) -> dict:
    """With resume=True, builds already saved in practice/partial.json (from a run that was stopped) are skipped.
    For the random arm this changes which random plans the remaining tasks get, but not how they are scored."""
    home = Path(home)
    d = home / "practice"
    d.mkdir(parents=True, exist_ok=True)
    partial_path = d / "partial.json"
    suite = [t for t in load_suite() if tasks is None or t.name in tasks]
    stamp, rows = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"), []
    if resume and partial_path.exists():
        saved = json.loads(partial_path.read_text(encoding="utf-8"))
        stamp, rows = saved["created"], saved["rows"]
    done = {(r["arm"], r["seed"], r["task"]) for r in rows}
    python, node = service.toolchain(home)
    for arm in arms:
        for seed in seeds:
            store = TaskStore(home / "practice" / "work" / stamp / f"{arm}_s{seed}")
            choose = _chooser(arm, home, llm, seed)
            for t in suite:
                if (arm, seed, t.name) in done:
                    continue
                rec = service.run_task(t.text, store, llm, choose, learn=False)
                res = hidden_score(store.project_dir(rec.id), t, python, node)
                rows.append(jsonable({"arm": arm, "seed": seed, "task": t.name, "kind": t.kind, "plan": rec.plan,
                                      "seconds": rec.parts.get("seconds"), **res}))
                partial_path.write_text(json.dumps({"created": stamp, "rows": rows}), encoding="utf-8")
                progress(arm, seed, t.name, res)
    rows = [r for r in rows if r["arm"] in arms and r["seed"] in seeds and r["task"] in {t.name for t in suite}]
    per_task = {t.name: {a: [r["rate"] for r in rows if r["task"] == t.name and r["arm"] == a] for a in arms}
                for t in suite}
    arm_stats = {}
    for arm in arms:
        rates = [r["rate"] for r in rows if r["arm"] == arm]
        arm_stats[arm] = {"mean": float(np.mean(rates)) if rates else 0.0,
                          "std": float(np.std(rates)) if rates else 0.0, "n": len(rates)}
    out = jsonable({"created": stamp, "arms": arm_stats, "seeds": seeds,
                    "tasks": {name: {a: float(np.mean(v)) if v else None for a, v in by.items()}
                              for name, by in per_task.items()},
                    "rows": rows})
    text = json.dumps(out, indent=1, allow_nan=False)
    (d / f"{stamp}.json").write_text(text, encoding="utf-8")
    (d / "latest.json").write_text(text, encoding="utf-8")
    partial_path.unlink(missing_ok=True)
    return out
