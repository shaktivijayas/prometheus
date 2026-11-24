"""Running one task end to end: choose a plan, run the team, score, store."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Callable

import numpy as np

from . import config
from .llm import LLM, OllamaClient
from .plan import DEFAULT_PLAN, TeamPlan, random_plan
from .scoring import score_attempt
from .store import TaskRecord, TaskStore
from .team import run_team


def ollama_client() -> OllamaClient:
    return OllamaClient()


def make_llm() -> LLM:
    client = ollama_client()
    client.check([config.models()["small"]])
    return client


def toolchain(home: Path | None = None) -> tuple[Path, str | None]:
    py = config.runtime_python(home)
    return (py if py.exists() else Path(sys.executable)), shutil.which("node")


def make_chooser(name: str, seed: int = 0) -> Callable[[str], tuple[TeamPlan, dict]]:
    rng = np.random.default_rng(seed)
    if name == "random":
        return lambda text: (random_plan(rng), {"reason": "random plan"})
    # "creator" uses the default plan until the Forge Creator exists (Task 6)
    return lambda text: (DEFAULT_PLAN, {"reason": "default plan"})


def run_task(text: str, store: TaskStore, llm: LLM, chooser: Callable[[str], tuple[TeamPlan, dict]],
             out: Path | None = None, on_event: Callable[[dict], None] = lambda e: None,
             rec: TaskRecord | None = None) -> TaskRecord:
    if out is not None and Path(out).exists():
        raise FileExistsError(f"{out} already exists; choose a new folder")
    rec = rec or store.new(text)
    python, node = toolchain(store.home)
    plan, info = chooser(text)
    rec.plan, rec.prediction, rec.status = plan.to_dict(), info, "running"
    store.save(rec)
    try:
        res = run_team(text, plan, llm, store.project_dir(rec.id), python, node, on_event=on_event)
    except Exception as exc:
        rec.status, rec.error = "failed", str(exc)
        store.save(rec)
        raise
    rec.parts = {"runs_ok": res.run_check.ok, "passed": res.tests.passed, "total": res.tests.total,
                 "open_issues": res.open_issues, "seconds": res.seconds}
    rec.score = score_attempt(**rec.parts)
    rec.status = "done"
    if out is not None:
        shutil.copytree(store.project_dir(rec.id), out)
        rec.out_dir = str(out)
    store.save(rec, res.board)
    return rec
