import pytest

from search import cosine, top_k


def test_cosine_same():
    assert cosine([1, 0], [1, 0]) == pytest.approx(1)


def test_cosine_orthogonal():
    assert cosine([1, 0], [0, 1]) == pytest.approx(0)


def test_cosine_opposite():
    assert cosine([1, 2], [-1, -2]) == pytest.approx(-1)


def test_cosine_ignores_length():
    assert cosine([1, 1], [5, 5]) == pytest.approx(1)


def test_cosine_zero_vector():
    assert cosine([0, 0], [1, 2]) == 0.0


def test_top_k_order_and_ties():
    assert top_k([1, 0], [[1, 0], [0, 1], [1, 1], [2, 0]], 3) == [0, 3, 2]


def test_top_k_one():
    assert top_k([0, 1], [[1, 0], [0, 3], [1, 1]], 1) == [1]
