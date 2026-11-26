import pytest
from smooth import ema, moving_average

def test_moving_average():
    assert moving_average([1, 2, 3, 4, 5], 3) == [2.0, 3.0, 4.0] and moving_average([1, 2], 3) == []

def test_ema():
    assert ema([10, 20, 30], 0.5) == pytest.approx([10, 15, 22.5])

def test_bad():
    with pytest.raises(ValueError):
        moving_average([1], 0)
    with pytest.raises(ValueError):
        ema([1], 0)
