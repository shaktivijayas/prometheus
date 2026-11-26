"""The Stage C training environment, all under <forge_home>/tuning (on D:): a CUDA venv, the base weights and
llama.cpp's GGUF converter. Separate from the engine venv, whose CPU torch stays untouched."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Callable

BASE_MODEL = "Qwen/Qwen2.5-Coder-1.5B-Instruct"  # Apache-2.0
TORCH_INDEX = "https://download.pytorch.org/whl/cu124"
PACKAGES = ["transformers>=4.46", "peft>=0.13", "bitsandbytes>=0.44", "accelerate", "datasets", "gguf",
            "sentencepiece", "protobuf"]


def paths(home: Path) -> dict[str, Path]:
    t = Path(home) / "tuning"
    return {"venv": t / "venv", "base": t / "base", "llamacpp": t / "llama.cpp", "hf_home": t / "hf",
            "tmp": t / "tmp", "pip_cache": t / "pip-cache"}


def venv_python(home: Path) -> Path:
    return paths(home)["venv"] / "Scripts" / "python.exe" if os.name == "nt" else paths(home)["venv"] / "bin" / "python"


def env(home: Path) -> dict[str, str]:
    p = paths(home)
    return {**os.environ, "TMP": str(p["tmp"]), "TEMP": str(p["tmp"]), "PIP_CACHE_DIR": str(p["pip_cache"]),
            "HF_HOME": str(p["hf_home"]), "HF_HUB_DISABLE_TELEMETRY": "1"}


def steps(home: Path) -> list[tuple[str, list[str]]]:
    p, py = paths(home), str(venv_python(home))
    fetch = (f"from huggingface_hub import snapshot_download; "
             f"snapshot_download({BASE_MODEL!r}, local_dir=r'{p['base']}')")
    return [
        ("venv", [sys.executable, "-m", "venv", str(p["venv"])]),
        ("cuda torch", [py, "-m", "pip", "install", "torch", "--index-url", TORCH_INDEX]),
        ("training packages", [py, "-m", "pip", "install", *PACKAGES]),
        ("base weights", [py, "-c", fetch]),
        ("converter", ["git", "clone", "--depth", "1", "https://github.com/ggml-org/llama.cpp", str(p["llamacpp"])]),
    ]


def _cuda_ok(home: Path) -> bool:
    py = venv_python(home)
    if not py.exists():
        return False
    r = subprocess.run([str(py), "-c", "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)"],
                       capture_output=True, env=env(home))
    return r.returncode == 0


def _packages_ok(home: Path) -> bool:
    py = venv_python(home)
    if not py.exists():
        return False
    r = subprocess.run([str(py), "-c", "import transformers, peft, bitsandbytes, accelerate, datasets"],
                       capture_output=True, env=env(home))
    return r.returncode == 0


def _done(home: Path, label: str) -> bool:
    p = paths(home)
    return {"venv": lambda: venv_python(home).exists(),
            "cuda torch": lambda: _cuda_ok(home),
            "training packages": lambda: _packages_ok(home),
            "base weights": lambda: (p["base"] / "config.json").exists(),
            "converter": lambda: (p["llamacpp"] / "convert_hf_to_gguf.py").exists()}[label]()


def check(home: Path) -> list[str]:
    """What is still missing; empty means ready to train."""
    p = paths(home)
    problems = []
    if not venv_python(home).exists():
        problems.append(f"training venv missing (with CUDA torch and the training packages): {p['venv']}")
    elif not _cuda_ok(home):
        problems.append("torch in the training venv cannot see the GPU (CUDA)")
    elif not _packages_ok(home):
        problems.append("training packages missing (transformers, peft, bitsandbytes, accelerate, datasets)")
    if not (p["base"] / "config.json").exists():
        problems.append(f"base weights missing: {p['base']} ({BASE_MODEL})")
    if not (p["llamacpp"] / "convert_hf_to_gguf.py").exists():
        problems.append(f"llama.cpp converter missing: {p['llamacpp']}")
    return problems


def _run(cmd: list[str], environ: dict) -> None:
    subprocess.run(cmd, env=environ, check=True)


def run_setup(home: Path, runner: Callable[[list[str], dict], None] = _run,
              say: Callable[[str], None] = lambda s: None) -> list[str]:
    """Run every step not done yet, in order. Returns what `check` still reports afterwards."""
    for d in ("tmp", "pip_cache", "hf_home"):
        paths(home)[d].mkdir(parents=True, exist_ok=True)
    for label, cmd in steps(home):
        if _done(home, label):
            say(f"  {label}: already done")
            continue
        say(f"  {label} ...")
        runner(cmd, env(home))
    return check(home) if runner is _run else []
