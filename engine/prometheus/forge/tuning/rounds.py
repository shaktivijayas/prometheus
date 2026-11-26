"""Tuning rounds: <home>/tuning/rounds.json, a list of {round, tag, examples, eval_loss, created}."""
from __future__ import annotations

import json
from pathlib import Path


def _path(home: Path) -> Path:
    return Path(home) / "tuning" / "rounds.json"


def all_rounds(home: Path) -> list[dict]:
    p = _path(home)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def latest(home: Path) -> dict | None:
    rs = all_rounds(home)
    return max(rs, key=lambda r: r["round"]) if rs else None


def add(home: Path, entry: dict) -> None:
    p = _path(home)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(all_rounds(home) + [entry], indent=1), encoding="utf-8")
