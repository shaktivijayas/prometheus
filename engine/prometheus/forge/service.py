"""Running one task end to end: choose a plan, run the team, score, store."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path
from typing import Callable

import numpy as np

from . import config
from .llm import LLM, OllamaClient
from .plan import TeamPlan, default_plan, random_plan
from .scoring import score_attempt
from .creator import Experience, ExperienceLog, ForgeCreator
from .features import task_features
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
    return lambda text: (default_plan(text), {"reason": "default plan"})


def creator_dir(home: Path) -> Path:
    return Path(home) / "creator"


def creator_chooser(home: Path, llm: LLM, explore: bool = True, seed: int | None = None):
    """The trained Forge Creator picks the plan. Its info carries the task features so the outcome can teach it."""
    creator = ForgeCreator.load(creator_dir(home))
    rng = np.random.default_rng(seed)

    def choose(text: str) -> tuple[TeamPlan, dict]:
        f = task_features(text, llm)
        plan, info = creator.choose(f, rng, explore=explore, default=default_plan(text))
        return plan, {**info, "features": f.tolist()}
    return choose


def relearn(home: Path) -> dict:
    d = creator_dir(home)
    creator = ForgeCreator.load(d)
    stats = creator.learn(ExperienceLog(d).all())
    creator.save(d)
    return {**stats, "version": creator.version}


def rate_task(store: TaskStore, task_id: str, rating: int, learn: bool = True) -> TaskRecord:
    rec = store.rate(task_id, rating)
    if learn and rec.score is not None and ExperienceLog(creator_dir(store.home)).set_score(task_id, rec.score):
        relearn(store.home)
    return rec


def run_task(text: str, store: TaskStore, llm: LLM, chooser: Callable[[str], tuple[TeamPlan, dict]],
             out: Path | None = None, on_event: Callable[[dict], None] = lambda e: None,
             rec: TaskRecord | None = None, learn: bool = True) -> TaskRecord:
    if out is not None and Path(out).exists():
        raise FileExistsError(f"{out} already exists; choose a new folder")
    rec = rec or store.new(text)
    python, node = toolchain(store.home)
    plan, info = chooser(text)
    features = info.get("features")
    rec.plan, rec.status = plan.to_dict(), "running"
    rec.prediction = {k: v for k, v in info.items() if k != "features"}
    rec.creator_version = None if info.get("version") is None else f"v{int(info['version']):03d}"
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
    if out is not None:
        shutil.copytree(store.project_dir(rec.id), out)
        rec.out_dir = str(out)
    store.save(rec, res.board)
    if learn and features is not None:  # learn before marking done, so "done" means the Creator has learned
        ExperienceLog(creator_dir(store.home)).add(Experience(rec.id, features, rec.plan, rec.score))
        relearn(store.home)
    rec.status = "done"
    store.save(rec)
    return rec


def demo_llm() -> LLM:
    """A scripted stand-in team (PROMETHEUS_FORGE_FAKE=1) for trying the UI before the models are installed."""
    import time

    from .llm import FakeLLM

    def script(system: str, messages: list[dict]) -> str:
        time.sleep(0.4)
        role = system.split()[3].rstrip(".,:")
        kind = messages[-1]["content"].split("\n", 1)[0].removeprefix("KIND: ").strip()
        if role == "planner":
            return ("## Plan\n- write an add function\n- test it\n## Files\n- calc.py | backend | add two numbers\n"
                    "- tests/test_calc.py | tester | tests\n")
        if kind in ("critique",):
            return "Looks fine to me."
        if role in ("backend", "architect", "frontend") and kind in ("write", "fix"):
            return "### FILE: calc.py\n```python\ndef add(a, b):\n    return a + b\n```\n"
        if role == "tester":
            return ("### FILE: tests/test_calc.py\n```python\nfrom calc import add\n\n\ndef test_add():\n"
                    "    assert add(2, 3) == 5\n```\n")
        if role == "reviewer":
            return "NO ISSUES"
        if role == "integrator":
            return "### FILE: README.md\n```markdown\n# Demo\n\nA demo project made by the scripted team.\n```\n"
        return "ok"
    return FakeLLM(script)


def creator_info(home: Path, store: TaskStore | None = None) -> dict:
    """The Creator's learning record: its version, how much it has seen, predicted vs actual per task (no task text)."""
    store = store or TaskStore(home)
    d = creator_dir(home)
    history = [{"task": r.id, "predicted": (r.prediction or {}).get("pred_mean"), "actual": r.score,
                "rating": r.rating, "version": r.creator_version, "plan": r.plan}
               for r in store.all() if r.status == "done"]
    return {"version": ForgeCreator.load(d).version, "n_experiences": len(ExperienceLog(d).all()), "history": history}


def task_detail(store: TaskStore, task_id: str, events: list[dict] | None = None) -> dict:
    from dataclasses import asdict
    board = store.board(task_id)
    if board is not None:
        board = {k: v for k, v in board.items() if k != "calls"}  # transcripts never leave forge_home
    return {"record": asdict(store.get(task_id)), "board": board, "events": events or []}
