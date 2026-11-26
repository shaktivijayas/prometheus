import pytest
from scale import minmax, zscore

def test_minmax():
    assert minmax([2, 4, 6]) == [0.0, 0.5, 1.0] and minmax([3, 3]) == [0.0, 0.0] and minmax([]) == []

def test_zscore():
    z = zscore([1, 2, 3])
    assert z == pytest.approx([-1.2247, 0.0, 1.2247], abs=1e-3) and zscore([5, 5]) == [0.0, 0.0]
