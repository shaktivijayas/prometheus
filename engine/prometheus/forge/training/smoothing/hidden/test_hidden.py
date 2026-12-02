import pytest

from smooth import ema, moving_average


def test_moving_average():
    assert moving_average([1, 2, 3, 4, 5], 3) == [2.0, 3.0, 4.0]


def test_moving_average_window_one():
    assert moving_average([4, 5], 1) == [4.0, 5.0]


def test_moving_average_full_window():
    assert moving_average([1, 2, 3], 3) == [2.0]


def test_window_longer_than_data():
    assert moving_average([1, 2], 3) == []


def test_ema():
    assert ema([10, 20, 30], 0.5) == pytest.approx([10, 15, 22.5])


def test_ema_alpha_one_follows_data():
    assert ema([3, 1, 4], 1) == pytest.approx([3, 1, 4])


def test_bad_window():
    with pytest.raises(ValueError):
        moving_average([1], 0)


def test_bad_alpha_zero():
    with pytest.raises(ValueError):
        ema([1], 0)


def test_bad_alpha_above_one():
    with pytest.raises(ValueError):
        ema([1], 1.5)
