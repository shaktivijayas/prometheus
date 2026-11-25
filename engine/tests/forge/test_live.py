"""Live check against real local models (Ollama). Skipped unless FORGE_LIVE=1.

Run: FORGE_LIVE=1 pytest -m live -s
"""
from __future__ import annotations

import os
import time

import pytest

from prometheus.forge import service
from prometheus.forge.plan import DEFAULT_PLAN
from prometheus.forge.practice_run import hidden_score, load_suite
from prometheus.forge.team import run_team

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("FORGE_LIVE") != "1", reason="set FORGE_LIVE=1 to run against real models"),
]


def test_live_wordcount_end_to_end(tmp_path):
    llm = service.make_llm()
    python, node = service.toolchain()
    task = next(t for t in load_suite() if t.name == "wordcount")
    t0 = time.perf_counter()
    result = run_team(task.text, DEFAULT_PLAN, llm, tmp_path / "project", python, node)
    score = hidden_score(tmp_path / "project", task, python, node)
    print(f"\nwordcount live: {time.perf_counter() - t0:.0f}s, {result.calls} model calls, "
          f"files {sorted(result.board.files)}, hidden {score['passed']}/{score['total']}")
    assert score["rate"] > 0
