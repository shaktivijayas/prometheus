import pytest
from search import cosine, top_k

def test_cosine():
    assert cosine([1, 0], [1, 0]) == pytest.approx(1) and cosine([1, 0], [0, 1]) == pytest.approx(0)
    assert cosine([0, 0], [1, 2]) == 0.0

def test_top_k():
    vecs = [[1, 0], [0, 1], [1, 1], [2, 0]]
    assert top_k([1, 0], vecs, 3) == [0, 3, 2]
