"""forge-tune: QLoRA the 1.5B child on harvested + real examples, convert to GGUF, register it in Ollama."""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from . import examples, rounds, setup_env

BASE_TAG = "qwen2.5-coder:1.5b"
TRAIN_SCRIPT = Path(__file__).with_name("train_lora.py")


def _read(path: Path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def _useful(e: dict) -> bool:
    """A reviewer reply of just NO ISSUES teaches the reviewer to approve everything, so it is not trained on."""
    return not (e.get("role") == "reviewer" and e["messages"][-1]["content"].strip() == "NO ISSUES")


def build_dataset(home: Path, store) -> tuple[Path, int, int]:
    """Write <home>/tuning/round{N}/data.jsonl (harvested + eligible real examples, de-duplicated) and return
    (path, total, new since the previous round)."""
    t = Path(home) / "tuning"
    last = rounds.latest(home)
    n = (last["round"] if last else 0) + 1
    rows, seen = [], set()
    for e in _read(t / "examples.jsonl") + examples.from_real_tasks(store):
        if e["id"] not in seen and _useful(e):
            seen.add(e["id"])
            rows.append(e)
    before = {e["id"] for e in _read(t / f"round{n - 1}" / "data.jsonl")} if last else set()
    out = t / f"round{n}" / "data.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in rows), encoding="utf-8")
    return out, len(rows), len([e for e in rows if e["id"] not in before])


def modelfile(gguf: Path, base_modelfile: str) -> str:
    """FROM the new GGUF, with the base model's chat TEMPLATE and stop tokens, so it is prompted the same way."""
    template = re.search(r'^TEMPLATE """.*?"""', base_modelfile, re.S | re.M)
    stops = re.findall(r"^PARAMETER stop .*$", base_modelfile, re.M)
    parts = [f"FROM {Path(gguf).as_posix()}"] + ([template.group(0)] if template else []) + stops
    return "\n".join(parts) + "\n"


def _run(cmd: list, environ: dict, capture: bool = False) -> str:
    res = subprocess.run([str(c) for c in cmd], env=environ, check=True, capture_output=capture, text=capture)
    return res.stdout if capture else ""


def free_gpu(runner: Callable[..., str], environ: dict) -> None:
    """Unload every model Ollama holds, so the trainer gets the whole 4 GB GPU. Errors are ignored: if Ollama is
    not running, there is nothing to free."""
    try:
        lines = runner(["ollama", "ps"], environ, capture=True).splitlines()
        names = [ln.split()[0] for ln in lines[1:] if ln.strip()] if lines and lines[0].startswith("NAME") else []
        for name in names:
            runner(["ollama", "stop", name], environ)
    except Exception:  # noqa: BLE001 - best effort
        pass


def run_tune(home: Path, store, resume: bool = False, min_new: int = 50,
             runner: Callable[..., str] = _run, say: Callable[[str], None] = lambda s: None,
             max_tokens: int | None = None) -> dict:
    home = Path(home)
    data, total, new = build_dataset(home, store)
    if new < min_new:
        return {"status": "not enough new examples", "new": new, "total": total, "min_new": min_new}
    out = data.parent
    n = int(out.name.removeprefix("round"))
    tag = f"forge-coder:1.5b-t{n}"
    p, py, env = setup_env.paths(home), setup_env.venv_python(home), setup_env.env(home)
    say(f"round {n}: {total} examples ({new} new); training ...")
    free_gpu(runner, env)
    runner([py, TRAIN_SCRIPT, "--base", p["base"], "--data", data, "--out", out] + (["--resume"] if resume else [])
           + (["--max-tokens", max_tokens] if max_tokens else []), env)
    say("converting to GGUF ...")
    gguf = out / "model.gguf"
    runner([py, p["llamacpp"] / "convert_hf_to_gguf.py", out / "merged", "--outtype", "q8_0", "--outfile", gguf], env)
    say(f"registering {tag} in Ollama ...")
    mf = out / "Modelfile"
    mf.write_text(modelfile(gguf, runner(["ollama", "show", BASE_TAG, "--modelfile"], env, capture=True)),
                  encoding="utf-8")
    runner(["ollama", "create", tag, "-f", mf], env)
    metrics = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    entry = {"round": n, "tag": tag, "examples": total, "eval_loss": metrics.get("eval_loss"),
             "created": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    rounds.add(home, entry)
    return {"status": "done", **entry}
