import pytest

from scale import minmax, zscore


def test_minmax():
    assert minmax([2, 4, 6]) == [0.0, 0.5, 1.0]


def test_minmax_unsorted():
    assert minmax([10, 0, 5]) == pytest.approx([1.0, 0.0, 0.5])


def test_minmax_all_equal():
    assert minmax([3, 3]) == [0.0, 0.0]


def test_minmax_empty():
    assert minmax([]) == []


def test_zscore():
    assert zscore([1, 2, 3]) == pytest.approx([-1.2247, 0.0, 1.2247], abs=1e-3)


def test_zscore_population_std():
    assert zscore([2, 4, 4, 4, 5, 5, 7, 9]) == pytest.approx([-1.5, -0.5, -0.5, -0.5, 0, 0, 1, 2])


def test_zscore_all_equal():
    assert zscore([5, 5]) == [0.0, 0.0]


def test_zscore_empty():
    assert zscore([]) == []
