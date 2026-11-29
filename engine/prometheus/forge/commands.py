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


def cmd_practice(args) -> None:
    from .practice_run import run_practice
    try:
        llm = service.make_llm()
    except ForgeSetupError as exc:
        _fail(str(exc))
    out = run_practice(args.arms.split(","), [int(x) for x in args.seeds.split(",")], llm, config.forge_home(),
                       tasks=args.tasks.split(",") if args.tasks else None, resume=args.resume,
                       progress=lambda arm, seed, name, r: print(f"  {arm} s{seed} {name}: hidden tests "
                                                                 f"{r['passed']}/{r['total']}", flush=True))
    print("\nhidden-test pass rate (mean +/- std over tasks and seeds)")
    for arm, st in out["arms"].items():
        print(f"  {arm:<8} {st['mean']:.3f} +/- {st['std']:.3f}  (n={st['n']})")


def cmd_harvest(args) -> None:
    from .tuning.harvest import run_harvest
    try:
        llm = service.make_llm()
    except ForgeSetupError as exc:
        _fail(str(exc))
    try:
        out = run_harvest(llm, config.forge_home(), attempts=args.attempts, resume=args.resume, mode=args.mode,
                          tasks=args.tasks.split(",") if args.tasks else None,
                          progress=lambda name, i, r: print(f"  {name} #{i}: hidden tests {r['passed']}/{r['total']}",
                                                            flush=True))
    except ValueError as exc:
        _fail(str(exc))
    print(f"\n{out['passed']}/{out['attempts']} attempts passed; {out['kept']} training examples so far")


def cmd_compare(args) -> None:
    from .compare import load_rows, paired_verdict
    d = config.forge_home() / "practice"
    paths = [Path(x) if Path(x).is_absolute() else d / x for x in args.runs.split(",")]
    try:
        v = paired_verdict(load_rows(paths), args.base, args.tuned)
    except (ValueError, OSError, KeyError) as exc:
        _fail(str(exc))
    print(f"{args.tuned} vs {args.base} over {v['n_tasks']} tasks (each averaged over its seeds)")
    print(f"  mean paired difference {v['mean_diff']:+.3f}, 95% interval [{v['ci_low']:+.3f}, {v['ci_high']:+.3f}]")
    for kind, (b, t) in v["per_kind"].items():
        print(f"  {kind:<8} {b:.3f} -> {t:.3f}")
    moved = {k: d for k, d in v["per_task"].items() if abs(d) > 1e-9}
    if moved:
        print("  moved: " + ", ".join(f"{k} {d:+.2f}" for k, d in sorted(moved.items(), key=lambda x: -x[1])))
    print(f"verdict: {v['verdict'].upper()} (clear gain needs mean >= +0.10 and the interval above 0)")


def cmd_tune_setup(args) -> None:
    from .tuning import setup_env
    home = config.forge_home()
    print(f"Stage C training environment in {home / 'tuning'} (about 6 GB of downloads)", flush=True)
    problems = setup_env.run_setup(home, say=lambda s: print(s, flush=True))
    if problems:
        _fail("still missing:\n  " + "\n  ".join(problems))
    print("ready")


def cmd_tune(args) -> None:
    from .store import TaskStore
    from .tuning import setup_env
    from .tuning.tune import run_tune
    home = config.forge_home()
    problems = setup_env.check(home)
    if problems:
        _fail("training environment not ready (run prometheus forge-tune-setup):\n  " + "\n  ".join(problems))
    out = run_tune(home, TaskStore(home), resume=args.resume, min_new=args.min_new, max_tokens=args.max_tokens,
                   say=lambda s: print(s, flush=True))
    if out["status"] != "done":
        print(f"{out['status']}: {out['new']} new of {out['total']} (need {out['min_new']})")
        return
    print(f"tuned child {out['tag']}: {out['examples']} examples, eval loss {out['eval_loss']:.4f}")


def cmd_serve(args) -> None:
    import os

    from .server import make_server
    dashboard = config.REPO_ROOT / "dashboard"
    dist = dashboard / "dist"
    if args.build or not (dist / "index.html").exists():
        print("building the dashboard ...", flush=True)
        subprocess.run("npm run build", cwd=dashboard, shell=True, check=True)
    fake = os.environ.get("PROMETHEUS_FORGE_FAKE") == "1"
    factory = service.demo_llm if fake else service.make_llm
    health = (lambda: None) if fake else None
    kw = {"health_check": health} if health else {}
    srv = make_server(config.forge_home(), dist, dashboard / "public" / "data", factory, port=args.port, **kw)
    print(f"PROMETHEUS lab with Forge: http://127.0.0.1:{srv.server_address[1]}/#/forge"
          + ("  (demo team: PROMETHEUS_FORGE_FAKE=1)" if fake else ""), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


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
    pr = sub.add_parser("forge-practice", help="measure plans on the practice suite's hidden tests")
    pr.add_argument("--arms", default="creator,default,random")
    pr.add_argument("--seeds", default="0")
    pr.add_argument("--tasks", default=None, help="comma-separated task names (default: all 20)")
    pr.add_argument("--resume", action="store_true", help="skip builds a stopped run already saved")
    pr.set_defaults(func=cmd_practice)
    hv = sub.add_parser("forge-harvest", help="Stage C: keep the children's passing work as training examples")
    hv.add_argument("--mode", choices=["mixed", "teacher", "self"], default="mixed",
                    help="mixed: small, 7B and random teams; teacher: the default team on 7B; self: on the tuned child")
    hv.add_argument("--attempts", type=int, default=None, help="per task (default: 3, or 8 in self mode)")
    hv.add_argument("--tasks", default=None, help="comma-separated training task names (default: all 60)")
    hv.add_argument("--resume", action="store_true", help="skip attempts a stopped run already made")
    hv.set_defaults(func=cmd_harvest)
    cp = sub.add_parser("forge-compare", help="Stage C: the clear-gain test, tuned team vs base team")
    cp.add_argument("--base", default="default")
    cp.add_argument("--tuned", default="default-tuned")
    cp.add_argument("--runs", default="latest.json",
                    help="comma-separated practice result files (in forge_home/practice unless absolute); later wins")
    cp.set_defaults(func=cmd_compare)
    sub.add_parser("forge-tune-setup", help="Stage C: training venv, base weights and GGUF converter on D:"
                   ).set_defaults(func=cmd_tune_setup)
    tn = sub.add_parser("forge-tune", help="Stage C: fine-tune the 1.5B child on passing work, register it in Ollama")
    tn.add_argument("--resume", action="store_true", help="continue training from the last checkpoint")
    tn.add_argument("--min-new", type=int, default=50, help="examples not used in the previous round")
    tn.add_argument("--max-tokens", type=int, default=None, help="longest example trained on (default: the trainer's)")
    tn.set_defaults(func=cmd_tune)
    sv = sub.add_parser("serve", help="run the lab dashboard with Forge on 127.0.0.1")
    sv.add_argument("--port", type=int, default=5190)
    sv.add_argument("--build", action="store_true", help="rebuild the dashboard first")
    sv.set_defaults(func=cmd_serve)
    s = sub.add_parser("forge-setup", help="check Ollama and models; optionally create the runtime venv")
    s.add_argument("--create-runtime", action="store_true")
    s.set_defaults(func=cmd_setup)
