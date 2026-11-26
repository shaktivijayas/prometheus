"""Team plans: which children the Creator creates for a task, and how they work together."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np

ROLES = ("planner", "architect", "frontend", "backend", "tester", "reviewer", "integrator")
REQUIRED = ("planner", "tester", "integrator")
OPTIONAL = ("architect", "frontend", "backend", "reviewer")
MODELS = ("small", "tuned", "large")  # tuned: the latest Stage C round (small if none)
TEMPS = (0.2, 0.5, 0.8)
MAX_ROUNDS = 3
PLAN_DIM = len(OPTIONAL) + len(ROLES) + (MAX_ROUNDS + 1) + 1 + len(ROLES)  # 23
MODEL_LEVEL = {"small": 0.0, "tuned": 0.5, "large": 1.0}  # one feature per role, so old checkpoints stay valid


@dataclass(frozen=True)
class TeamPlan:
    roles: tuple[str, ...]
    model: dict[str, str] = field(default_factory=dict)   # role -> "small" | "tuned" | "large"
    rounds: int = 1                                         # review-and-fix rounds, 0..3
    debate: bool = False                                    # children may challenge the plan before coding
    temp: dict[str, int] = field(default_factory=dict)      # role -> index into TEMPS

    def validated(self) -> "TeamPlan":
        wanted = set(self.roles) | set(REQUIRED)
        roles = tuple(r for r in ROLES if r in wanted)
        model = {r: self.model.get(r, "small") if self.model.get(r) in MODELS else "small" for r in roles}
        temp = {r: int(min(max(int(self.temp.get(r, 0)), 0), len(TEMPS) - 1)) for r in roles}
        rounds = int(min(max(int(self.rounds), 0), MAX_ROUNDS))
        return TeamPlan(roles, model, rounds, bool(self.debate), temp)

    def to_vector(self) -> np.ndarray:
        p = self.validated()
        v = [1.0 if r in p.roles else 0.0 for r in OPTIONAL]
        v += [MODEL_LEVEL[p.model[r]] if r in p.roles else 0.0 for r in ROLES]
        v += [1.0 if p.rounds == k else 0.0 for k in range(MAX_ROUNDS + 1)]
        v += [1.0 if p.debate else 0.0]
        v += [p.temp[r] / (len(TEMPS) - 1) if r in p.roles else 0.0 for r in ROLES]
        return np.asarray(v, dtype=np.float32)

    def to_dict(self) -> dict:
        p = self.validated()
        return {"roles": list(p.roles), "model": dict(p.model), "rounds": p.rounds, "debate": p.debate,
                "temp": dict(p.temp)}

    @classmethod
    def from_dict(cls, d: dict) -> "TeamPlan":
        return cls(tuple(d.get("roles", ())), dict(d.get("model", {})), int(d.get("rounds", 1)),
                   bool(d.get("debate", False)), {k: int(v) for k, v in d.get("temp", {}).items()}).validated()

    def describe(self) -> str:
        p = self.validated()
        team = ", ".join(f"{r}{'' if p.model[r] == 'small' else f' ({p.model[r]})'}" for r in p.roles)
        return f"{team}; {p.rounds} review round{'s' if p.rounds != 1 else ''}{'; debate' if p.debate else ''}"


DEFAULT_PLAN = TeamPlan(("planner", "backend", "tester", "reviewer", "integrator"), {}, 1, False,
                        {"planner": 1}).validated()
WEB_PLAN = TeamPlan(("planner", "frontend", "tester", "reviewer", "integrator"), {}, 1, False,
                    {"planner": 1}).validated()
FULLSTACK_PLAN = TeamPlan(("planner", "frontend", "backend", "tester", "reviewer", "integrator"), {}, 1, False,
                          {"planner": 1}).validated()

WEB_WORDS = {"page", "webpage", "website", "html", "css", "javascript", "frontend", "browser", "ui"}
API_WORDS = {"api", "fastapi", "flask", "server", "endpoint", "endpoints", "backend", "database", "rest"}


def default_plan(text: str) -> TeamPlan:
    """The team to start with before the Creator has learned anything: staffed for the kind of project asked for."""
    words = set(re.findall(r"[a-z]+", (text or "").lower()))
    web, api = bool(words & WEB_WORDS), bool(words & API_WORDS)
    if web and api:
        return FULLSTACK_PLAN
    return WEB_PLAN if web else DEFAULT_PLAN


def random_plan(rng: np.random.Generator) -> TeamPlan:
    roles = [r for r in OPTIONAL if rng.random() < 0.5]
    model = {r: MODELS[int(rng.integers(len(MODELS)))] for r in ROLES}
    temp = {r: int(rng.integers(len(TEMPS))) for r in ROLES}
    return TeamPlan(tuple(roles), model, int(rng.integers(MAX_ROUNDS + 1)), bool(rng.random() < 0.5),
                    temp).validated()


def candidate_plans(rng: np.random.Generator, n: int = 256) -> list[TeamPlan]:
    plans = [DEFAULT_PLAN, WEB_PLAN, FULLSTACK_PLAN]
    seen = {p.to_vector().tobytes() for p in plans}
    tries = 0
    while len(plans) < n and tries < n * 50:
        tries += 1
        p = random_plan(rng)
        key = p.to_vector().tobytes()
        if key not in seen:
            seen.add(key)
            plans.append(p)
    return plans
