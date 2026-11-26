"""The Forge Creator: a network we train that learns which team plan works for which task.

Tasks are expensive (minutes each), so it learns as a contextual bandit: an ensemble of small networks predicts
each plan's score for this task; it picks the plan with the best upper-confidence score (mean + beta * spread),
and retrains on every outcome. Spread across the ensemble is its uncertainty, so it tries plans it is unsure of.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch
from torch import nn

from ..jsonutil import jsonable
from .features import TASK_DIM
from .plan import DEFAULT_PLAN, PLAN_DIM, TeamPlan, candidate_plans

MIN_EXPERIENCE = 3


@dataclass
class Experience:
    task_id: str
    features: list[float]
    plan: dict
    score: float


class ExperienceLog:
    def __init__(self, directory: Path):
        self.path = Path(directory) / "experience.json"

    def all(self) -> list[Experience]:
        if not self.path.exists():
            return []
        return [Experience(**e) for e in json.loads(self.path.read_text(encoding="utf-8"))]

    def _write(self, items: list[Experience]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(jsonable([asdict(e) for e in items]), allow_nan=False), encoding="utf-8")

    def add(self, exp: Experience) -> None:
        items = [e for e in self.all() if e.task_id != exp.task_id]
        self._write(items + [exp])

    def set_score(self, task_id: str, score: float) -> bool:
        items = self.all()
        hit = False
        for e in items:
            if e.task_id == task_id:
                e.score, hit = float(score), True
        if hit:
            self._write(items)
        return hit


def _net(hidden: int) -> nn.Module:
    return nn.Sequential(nn.Linear(TASK_DIM + PLAN_DIM, hidden), nn.ReLU(), nn.Linear(hidden, hidden), nn.ReLU(),
                         nn.Linear(hidden, 1), nn.Sigmoid())


class ForgeCreator:
    def __init__(self, k: int = 5, hidden: int = 64, beta: float = 1.0, seed: int = 0, epochs: int = 200):
        self.k, self.hidden, self.beta, self.seed, self.epochs = k, hidden, beta, seed, epochs
        torch.manual_seed(seed)
        self.nets = [_net(hidden) for _ in range(k)]
        self.version = 0
        self.n_seen = 0

    # ----- deciding -------------------------------------------------------
    def _predict(self, features: np.ndarray, plans: list[TeamPlan]) -> np.ndarray:
        f = np.nan_to_num(np.asarray(features, dtype=np.float32))
        x = np.concatenate([np.repeat(f[None, :], len(plans), 0), np.stack([p.to_vector() for p in plans])], 1)
        xt = torch.from_numpy(x)
        with torch.no_grad():
            return np.stack([net(xt).squeeze(-1).numpy() for net in self.nets])  # [k, n]

    def choose(self, features: np.ndarray, rng: np.random.Generator, explore: bool = True,
               default: TeamPlan = DEFAULT_PLAN) -> tuple[TeamPlan, dict]:
        if self.n_seen < MIN_EXPERIENCE:
            return default, {"pred_mean": None, "pred_std": None, "ucb": None, "version": self.version,
                                  "reason": f"learning: default plan until {MIN_EXPERIENCE} tasks are done"}
        plans = candidate_plans(rng)
        preds = self._predict(features, plans)
        mean, std = preds.mean(0), preds.std(0)
        value = mean + self.beta * std if explore else mean
        i = int(np.argmax(value))
        why = "best predicted plan" + (" (with an exploration bonus for uncertainty)" if explore else "")
        return plans[i], {"pred_mean": float(mean[i]), "pred_std": float(std[i]), "ucb": float(value[i]),
                          "version": self.version, "reason": why}

    # ----- learning -------------------------------------------------------
    def learn(self, experiences: list[Experience]) -> dict:
        self.n_seen = len(experiences)
        if not experiences:
            return {"loss": None, "n": 0}
        x = np.stack([np.concatenate([np.nan_to_num(np.asarray(e.features, dtype=np.float32)),
                                      TeamPlan.from_dict(e.plan).to_vector()]) for e in experiences])
        y = np.clip(np.array([e.score for e in experiences], dtype=np.float32), 0, 1)
        rng = np.random.default_rng(self.seed + 1000 * (self.version + 1))
        losses = []
        for net in self.nets:
            idx = rng.integers(len(y), size=len(y))  # bootstrap: each member sees a different resample
            xt, yt = torch.from_numpy(x[idx]), torch.from_numpy(y[idx])
            opt = torch.optim.Adam(net.parameters(), lr=1e-3)
            for _ in range(self.epochs):
                opt.zero_grad()
                loss = ((net(xt).squeeze(-1) - yt) ** 2).mean()
                loss.backward()
                opt.step()
            losses.append(float(loss.item()))
        self.version += 1
        return {"loss": float(np.mean(losses)), "n": len(y)}

    # ----- checkpoints ----------------------------------------------------
    def save(self, directory: Path) -> Path:
        d = Path(directory)
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"creator_v{self.version:03d}.pt"
        torch.save({"nets": [n.state_dict() for n in self.nets], "version": self.version, "n_seen": self.n_seen,
                    "k": self.k, "hidden": self.hidden, "beta": self.beta, "seed": self.seed}, path)
        index_path = d / "index.json"
        index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else []
        index = [e for e in index if e["version"] != self.version] + [
            {"version": self.version, "n": self.n_seen, "file": path.name}]
        index_path.write_text(json.dumps(index), encoding="utf-8")
        return path

    @classmethod
    def load(cls, directory: Path) -> "ForgeCreator":
        index_path = Path(directory) / "index.json"
        if not index_path.exists():
            return cls()
        latest = max(json.loads(index_path.read_text(encoding="utf-8")), key=lambda e: e["version"])
        state = torch.load(Path(directory) / latest["file"], weights_only=False)
        c = cls(k=state["k"], hidden=state["hidden"], beta=state["beta"], seed=state["seed"])
        c.version, c.n_seen = state["version"], state["n_seen"]
        saved_in = state["nets"][0]["0.weight"].shape[1]
        if saved_in != TASK_DIM + PLAN_DIM:  # the plan format grew (e.g. Stage C's "tuned"): relearn from experience
            c.learn(ExperienceLog(directory).all())
            return c
        for net, sd in zip(c.nets, state["nets"]):
            net.load_state_dict(sd)
        return c
