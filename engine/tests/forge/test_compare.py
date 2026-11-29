"""forge-compare: the fixed clear-gain test for a tuned team against the base team."""
import json

import pytest

from prometheus.forge.compare import load_rows, paired_verdict


def _rows(diffs, base=0.4, seeds=(0, 1, 2)):
    rows = []
    for k, d in enumerate(diffs):
        for s in seeds:
            rows.append({"arm": "default", "seed": s, "task": f"t{k}", "kind": "script", "rate": base})
            rows.append({"arm": "default-tuned", "seed": s, "task": f"t{k}", "kind": "script", "rate": base + d})
    return rows


def test_clear_gain_when_every_task_improves():
    v = paired_verdict(_rows([0.2] * 20), "default", "default-tuned")
    assert v["verdict"] == "clear gain" and v["mean_diff"] == pytest.approx(0.2) and v["ci_low"] > 0
    assert v["n_tasks"] == 20


def test_no_gain_when_differences_cancel():
    v = paired_verdict(_rows([0.5] * 10 + [-0.5] * 10, base=0.5), "default", "default-tuned")
    assert v["verdict"] == "no gain"


def test_worse_when_tuned_drops():
    assert paired_verdict(_rows([-0.3] * 20), "default", "default-tuned")["verdict"] == "worse"


def test_small_positive_gain_is_not_clear():
    v = paired_verdict(_rows([0.05] * 20), "default", "default-tuned")
    assert v["verdict"] == "gain below +0.10" and v["ci_low"] > 0


def test_only_shared_tasks_are_compared():
    rows = _rows([0.2] * 5) + [{"arm": "default", "seed": 0, "task": "extra", "kind": "web", "rate": 1.0}]
    assert paired_verdict(rows, "default", "default-tuned")["n_tasks"] == 5


def test_no_shared_tasks_raises():
    rows = [{"arm": "default", "seed": 0, "task": "a", "kind": "web", "rate": 1.0}]
    with pytest.raises(ValueError, match="no tasks"):
        paired_verdict(rows, "default", "default-tuned")


def test_load_rows_later_file_wins(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"rows": [{"arm": "default", "seed": 0, "task": "t", "kind": "web", "rate": 0.0}]}))
    b.write_text(json.dumps({"rows": [{"arm": "default", "seed": 0, "task": "t", "kind": "web", "rate": 1.0},
                                      {"arm": "default", "seed": 1, "task": "t", "kind": "web", "rate": 0.5}]}))
    rows = load_rows([a, b])
    assert sorted((r["seed"], r["rate"]) for r in rows) == [(0, 1.0), (1, 0.5)]
