"""Task records on disk: <home>/tasks/<id>/{task.json, board.json, project/}."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from ..jsonutil import jsonable
from .scoring import score_attempt


@dataclass
class TaskRecord:
    id: str
    created: str
    text: str
    status: str = "queued"          # queued | running | done | failed
    plan: dict | None = None
    prediction: dict | None = None
    parts: dict = field(default_factory=dict)
    score: float | None = None
    rating: int | None = None
    creator_version: str | None = None
    out_dir: str | None = None
    error: str | None = None


class TaskStore:
    def __init__(self, home: Path):
        self.home = Path(home)
        self.root = self.home / "tasks"
        self.root.mkdir(parents=True, exist_ok=True)

    def _dir(self, id_: str) -> Path:
        return self.root / id_

    def project_dir(self, id_: str) -> Path:
        return self._dir(id_) / "project"

    def new(self, text: str) -> TaskRecord:
        nums = [int(p.name[1:]) for p in self.root.glob("T[0-9]*") if p.name[1:].isdigit()]
        rec = TaskRecord(f"T{max(nums, default=0) + 1:04d}", datetime.now(timezone.utc).isoformat(timespec="seconds"),
                         text)
        self.save(rec)
        return rec

    def save(self, rec: TaskRecord, board=None) -> None:
        d = self._dir(rec.id)
        d.mkdir(parents=True, exist_ok=True)
        (d / "task.json").write_text(json.dumps(jsonable(asdict(rec)), indent=1, allow_nan=False), encoding="utf-8")
        if board is not None:
            (d / "board.json").write_text(json.dumps(jsonable(board.to_dict()), allow_nan=False), encoding="utf-8")

    def get(self, id_: str) -> TaskRecord:
        p = self._dir(id_) / "task.json"
        if not p.exists():
            raise KeyError(id_)
        return TaskRecord(**json.loads(p.read_text(encoding="utf-8")))

    def board(self, id_: str) -> dict | None:
        p = self._dir(id_) / "board.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def all(self) -> list[TaskRecord]:
        return [self.get(p.name) for p in sorted(self.root.glob("T[0-9]*")) if (p / "task.json").exists()]

    def rate(self, id_: str, rating: int) -> TaskRecord:
        if rating not in (1, -1):
            raise ValueError("rating must be 1 (up) or -1 (down)")
        rec = self.get(id_)
        rec.rating = rating
        if rec.parts:
            p = rec.parts
            rec.score = score_attempt(p["runs_ok"], p["passed"], p["total"], p["open_issues"], p["seconds"], rating)
        self.save(rec)
        return rec
