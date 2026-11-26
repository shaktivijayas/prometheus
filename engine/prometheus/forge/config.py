"""Where Forge keeps its data, and which local models it uses."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

# Apache-2.0 / MIT weights only. Never add qwen2.5-coder:3b (research licence).
DEFAULT_MODELS = {"small": "qwen2.5-coder:1.5b", "large": "qwen2.5-coder:7b", "embed": "nomic-embed-text"}


def forge_home() -> Path:
    """Forge's data folder (tasks, Creator checkpoints, runtime venv). Personal: gitignored."""
    env = os.environ.get("PROMETHEUS_FORGE_HOME")
    return Path(env) if env else REPO_ROOT / "forge_home"


def models(home: Path | None = None) -> dict[str, str]:
    """Ollama tags by size word. "tuned" is the latest Stage C round in <home>/tuning, or the small model."""
    from .tuning import rounds
    out = dict(DEFAULT_MODELS)
    env = os.environ.get("PROMETHEUS_FORGE_MODELS")
    if env:
        out.update({k: str(v) for k, v in json.loads(env).items() if k in DEFAULT_MODELS})
    latest = rounds.latest(home if home is not None else forge_home())
    out["tuned"] = latest["tag"] if latest else out["small"]
    return out


def runtime_python(home: Path | None = None) -> Path:
    """Python of the separate venv generated projects run in (pytest, fastapi, scikit-learn, ...)."""
    venv = (home or forge_home()) / "runtime-venv"
    return venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
