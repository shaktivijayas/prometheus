"""Scoring one team attempt, 0..1."""
from __future__ import annotations


def score_attempt(runs_ok: bool, passed: int, total: int, open_issues: int, seconds: float,
                  rating: int | None = None) -> float:
    rate = passed / total if total else 0.0
    base = (0.35 * float(runs_ok) + 0.45 * rate + 0.20 * (1 - min(open_issues, 5) / 5)
            - 0.05 * min(seconds / 1800, 1))
    if rating == 1:
        base = 0.5 * base + 0.5
    elif rating == -1:
        base = 0.5 * base
    return round(min(max(base, 0.0), 1.0), 6)
