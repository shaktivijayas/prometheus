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
from .sandbox import check_runs, run_pytest
from .store import TaskStore

SUITE_DIR = Path(__file__).parent / "practice"
ARMS = ("creator", "default", "random")


@dataclass
class PracticeTask:
    name: str
    kind: str
    text: str
    hidden_dir: Path


def load_suite() -> list[PracticeTask]:
    entries = json.loads((SUITE_DIR / "suite.json").read_text(encoding="utf-8"))
    return [PracticeTask(e["name"], e["kind"], (SUITE_DIR / e["name"] / "task.md").read_text(encoding="utf-8"),
                         SUITE_DIR / e["name"] / "hidden") for e in entries]


def hidden_score(project: Path, task: PracticeTask, python: Path, node: str | None) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        hidden = Path(tmp) / "hidden"
        shutil.copytree(task.hidden_dir, hidden)
        rep = run_pytest(project, python, timeout=300, tests=hidden)
    runs_ok = check_runs(project, python, node).ok
    rate = rep.passed / rep.total if rep.total else 0.0
    return {"passed": rep.passed, "total": rep.total, "rate": round(rate, 6), "runs_ok": runs_ok}


def _chooser(arm: str, home: Path, llm: LLM, seed: int):
    if arm == "creator":
        return service.creator_chooser(home, llm, explore=False, seed=seed)
    return service.make_chooser(arm, seed=seed)


def run_practice(arms: list[str], seeds: list[int], llm: LLM, home: Path, tasks: list[str] | None = None,
                 progress: Callable[[str, int, str, dict], None] = lambda *a: None) -> dict:
    home = Path(home)
    suite = [t for t in load_suite() if tasks is None or t.name in tasks]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    python, node = service.toolchain(home)
    per_task: dict[str, dict[str, list[float]]] = {t.name: {a: [] for a in arms} for t in suite}
    rows = []
    for arm in arms:
        for seed in seeds:
            store = TaskStore(home / "practice" / "work" / stamp / f"{arm}_s{seed}")
            choose = _chooser(arm, home, llm, seed)
            for t in suite:
                rec = service.run_task(t.text, store, llm, choose, learn=False)
                res = hidden_score(store.project_dir(rec.id), t, python, node)
                per_task[t.name][arm].append(res["rate"])
                rows.append({"arm": arm, "seed": seed, "task": t.name, "kind": t.kind, "plan": rec.plan,
                             "seconds": rec.parts.get("seconds"), **res})
                progress(arm, seed, t.name, res)
    arm_stats = {}
    for arm in arms:
        rates = [r["rate"] for r in rows if r["arm"] == arm]
        arm_stats[arm] = {"mean": float(np.mean(rates)) if rates else 0.0,
                          "std": float(np.std(rates)) if rates else 0.0, "n": len(rates)}
    out = jsonable({"created": stamp, "arms": arm_stats, "seeds": seeds,
                    "tasks": {name: {a: float(np.mean(v)) if v else None for a, v in by.items()}
                              for name, by in per_task.items()},
                    "rows": rows})
    d = home / "practice"
    d.mkdir(parents=True, exist_ok=True)
    text = json.dumps(out, indent=1, allow_nan=False)
    (d / f"{stamp}.json").write_text(text, encoding="utf-8")
    (d / "latest.json").write_text(text, encoding="utf-8")
    return out
