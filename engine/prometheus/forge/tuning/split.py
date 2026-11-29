"""Hold out whole tasks for the tuning eval set, so eval loss measures unseen tasks.

Pure Python with no package imports: train_lora.py runs in the training venv and loads this file by path."""
from __future__ import annotations

import random


def task_of(source: str) -> str:
    """The training task an example came from: train:<task>:<i>, teacher:<task>:<i>, self:r<N>:<task>:<i>.
    Anything else (such as real:<id>) is its own group."""
    parts = source.split(":")
    if parts[0] == "self" and len(parts) >= 4:
        return parts[2]
    if parts[0] in ("train", "teacher") and len(parts) >= 3:
        return parts[1]
    return source


def split_by_task(rows: list[dict], frac: float = 0.1, seed: int = 0) -> tuple[list[dict], list[dict]]:
    """(train, eval): about `frac` of the tasks go to eval. With fewer than two tasks, rows are split instead."""
    rng = random.Random(seed)
    tasks = sorted({task_of(r.get("source", "")) for r in rows})
    if len(tasks) < 2:
        shuffled = rows[:]
        rng.shuffle(shuffled)
        n = min(max(1, round(len(rows) * frac)), len(rows) - 1)
        return shuffled[n:], shuffled[:n]
    held = set(rng.sample(tasks, min(max(1, round(len(tasks) * frac)), len(tasks) - 1)))
    return ([r for r in rows if task_of(r.get("source", "")) not in held],
            [r for r in rows if task_of(r.get("source", "")) in held])
