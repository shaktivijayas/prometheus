import pytest

from metrics import confusion, report

T = ["cat", "cat", "dog", "dog", "dog"]
P = ["cat", "dog", "dog", "dog", "cat"]


def test_confusion():
    assert confusion(T, P, ["cat", "dog"]) == [[1, 1], [1, 2]]


def test_confusion_follows_label_order():
    assert confusion(T, P, ["dog", "cat"]) == [[2, 1], [1, 1]]


def test_precision():
    assert report(T, P, ["cat", "dog"])["dog"]["precision"] == pytest.approx(2 / 3)


def test_recall():
    assert report(T, P, ["cat", "dog"])["dog"]["recall"] == pytest.approx(2 / 3)


def test_f1():
    assert report(T, P, ["cat", "dog"])["cat"]["f1"] == pytest.approx(0.5)


def test_unused_label_all_zero():
    assert report(T, P, ["cat", "dog", "fox"])["fox"] == {"precision": 0.0, "recall": 0.0, "f1": 0.0}


def test_perfect():
    r = report(["a", "b"], ["a", "b"], ["a", "b"])
    assert r["a"] == {"precision": 1.0, "recall": 1.0, "f1": 1.0}
