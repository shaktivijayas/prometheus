from sklearn.datasets import load_iris

from flowers import evaluate, train


def test_accuracy_seed_0():
    assert evaluate(train(0), 0) >= 0.9


def test_accuracy_seed_1():
    assert evaluate(train(1), 1) >= 0.9


def test_accuracy_is_a_fraction():
    acc = evaluate(train(0), 0)
    assert 0.0 <= acc <= 1.0


def test_predicts_species_ids():
    assert set(train(1).predict(load_iris().data[:5])) <= {0, 1, 2}


def test_same_seed_same_accuracy():
    assert evaluate(train(2), 2) == evaluate(train(2), 2)
