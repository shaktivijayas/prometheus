"""The fixed clear-gain test (Stage C round 2): is the tuned team really better than the base team?

Each task's rate is averaged over seeds per arm; the statistic is the mean over tasks of (tuned - base), with a 95%
bootstrap interval over tasks. Clear gain: mean >= +0.10 and the interval's lower end above 0."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

CLEAR_GAIN = 0.10


def load_rows(paths: list[Path]) -> list[dict]:
    """Rows from several practice result files; for the same (arm, seed, task) the later file wins."""
    by_key: dict[tuple, dict] = {}
    for p in paths:
        for r in json.loads(Path(p).read_text(encoding="utf-8"))["rows"]:
            by_key[(r["arm"], r["seed"], r["task"])] = r
    return list(by_key.values())


def _task_means(rows: list[dict], arm: str) -> dict[str, float]:
    rates = defaultdict(list)
    for r in rows:
        if r["arm"] == arm:
            rates[r["task"]].append(r["rate"])
    return {t: float(np.mean(v)) for t, v in rates.items()}


def paired_verdict(rows: list[dict], base: str, tuned: str, resamples: int = 10000, seed: int = 0) -> dict:
    b, t = _task_means(rows, base), _task_means(rows, tuned)
    tasks = sorted(set(b) & set(t))
    if not tasks:
        raise ValueError(f"no tasks have results for both {base!r} and {tuned!r}")
    diffs = np.array([t[k] - b[k] for k in tasks])
    rng = np.random.default_rng(seed)
    boots = diffs[rng.integers(0, len(diffs), size=(resamples, len(diffs)))].mean(axis=1)
    mean, lo, hi = float(diffs.mean()), float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))
    if hi < 0:
        verdict = "worse"
    elif lo <= 0:
        verdict = "no gain"
    elif mean >= CLEAR_GAIN - 1e-9:
        verdict = "clear gain"
    else:
        verdict = "gain below +0.10"
    kinds = {r["task"]: r.get("kind", "?") for r in rows}
    per_kind = {}
    for kind in sorted({kinds[k] for k in tasks}):
        ks = [k for k in tasks if kinds[k] == kind]
        per_kind[kind] = (float(np.mean([b[k] for k in ks])), float(np.mean([t[k] for k in ks])))
    return {"mean_diff": mean, "ci_low": lo, "ci_high": hi, "n_tasks": len(tasks), "verdict": verdict,
            "per_task": {k: float(d) for k, d in zip(tasks, diffs)}, "per_kind": per_kind}
