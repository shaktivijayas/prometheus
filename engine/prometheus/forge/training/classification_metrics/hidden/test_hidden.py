import pytest
from metrics import confusion, report

T = ["cat", "cat", "dog", "dog", "dog"]
P = ["cat", "dog", "dog", "dog", "cat"]

def test_confusion():
    assert confusion(T, P, ["cat", "dog"]) == [[1, 1], [1, 2]]

def test_report():
    r = report(T, P, ["cat", "dog", "fox"])
    assert r["dog"]["precision"] == pytest.approx(2 / 3) and r["dog"]["recall"] == pytest.approx(2 / 3)
    assert r["cat"]["f1"] == pytest.approx(0.5) and r["fox"] == {"precision": 0.0, "recall": 0.0, "f1": 0.0}
