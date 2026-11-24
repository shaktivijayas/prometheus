"""CLI: forge, forge-rate, forge-list, forge-setup."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from . import config, service
from .llm import ForgeSetupError
from .plan import TeamPlan
from .store import TaskStore

RUNTIME_PACKAGES = ["pytest", "fastapi", "httpx", "uvicorn", "numpy", "scikit-learn"]


def _fail(msg: str) -> None:
    print(f"forge: {msg}".replace("\n", " "), file=sys.stderr)
    raise SystemExit(2)


def cmd_forge(args) -> None:
    store = TaskStore(config.forge_home())
    out = Path(args.out) if args.out else None
    if out is not None and out.exists():
        _fail(f"{out} already exists; choose a new folder")
    try:
        llm = service.make_llm()
        chooser = (service.creator_chooser(store.home, llm) if args.plan == "creator"
                   else service.make_chooser(args.plan))
        rec = service.run_task(args.text, store, llm, chooser, out=out,
                               on_event=lambda e: print(f"  [{e['round']}] {e['role']}: {e['kind']}", flush=True))
    except ForgeSetupError as exc:
        _fail(str(exc))
    p = rec.parts
    print(f"{rec.id} done: team {TeamPlan.from_dict(rec.plan).describe()}")
    print(f"  runs {'yes' if p['runs_ok'] else 'no'} · tests {p['passed']}/{p['total']} · open issues "
          f"{p['open_issues']} · {p['seconds']:.0f}s · score {rec.score:.2f}")
    print(f"  project: {rec.out_dir or store.project_dir(rec.id)}")


def cmd_rate(args) -> None:
    try:
        rec = service.rate_task(TaskStore(config.forge_home()), args.id, 1 if args.rating == "up" else -1)
    except KeyError:
        _fail(f"no task {args.id}")
    print(f"{rec.id} rated {args.rating}; score now {rec.score:.2f}")


def cmd_list(args) -> None:
    for r in TaskStore(config.forge_home()).all():
        score = f"{r.score:.2f}" if r.score is not None else "  - "
        print(f"{r.id}  {r.status:<7} {score}  {r.text[:60]}")


def cmd_setup(args) -> None:
    m = config.models()
    try:
        service.ollama_client().check([m["small"], m["large"], m["embed"]])
    except ForgeSetupError as exc:
        _fail(str(exc))
    if args.create_runtime:
        venv = config.forge_home() / "runtime-venv"
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        subprocess.run([str(config.runtime_python()), "-m", "pip", "install", *RUNTIME_PACKAGES], check=True)
    print("all set: " + ", ".join(m.values()))


def add_commands(sub) -> None:
    f = sub.add_parser("forge", help="build a project from a task with a team of local models")
    f.add_argument("text")
    f.add_argument("--out", default=None)
    f.add_argument("--plan", choices=["creator", "default", "random"], default="creator")
    f.set_defaults(func=cmd_forge)
    r = sub.add_parser("forge-rate", help="rate a Forge task up or down")
    r.add_argument("id")
    r.add_argument("rating", choices=["up", "down"])
    r.set_defaults(func=cmd_rate)
    sub.add_parser("forge-list", help="list Forge tasks").set_defaults(func=cmd_list)
    s = sub.add_parser("forge-setup", help="check Ollama and models; optionally create the runtime venv")
    s.add_argument("--create-runtime", action="store_true")
    s.set_defaults(func=cmd_setup)
