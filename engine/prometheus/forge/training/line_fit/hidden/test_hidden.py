import pytest

from fit import fit_line, predict


def test_exact_slope():
    assert fit_line([0, 1, 2, 3], [1, 3, 5, 7])[0] == pytest.approx(2)


def test_exact_intercept():
    assert fit_line([0, 1, 2, 3], [1, 3, 5, 7])[1] == pytest.approx(1)


def test_predict():
    assert predict(fit_line([0, 1, 2, 3], [1, 3, 5, 7]), 10) == pytest.approx(21)


def test_noisy():
    assert fit_line([1, 2, 3, 4], [2.1, 3.9, 6.2, 7.8])[0] == pytest.approx(1.94, abs=0.01)


def test_negative_slope():
    s, b = fit_line([0, 1, 2], [4, 2, 0])
    assert s == pytest.approx(-2) and b == pytest.approx(4)


def test_two_points():
    assert fit_line([1, 3], [1, 5])[0] == pytest.approx(2)


def test_all_x_equal_raises():
    with pytest.raises(ValueError):
        fit_line([1, 1], [2, 3])


def test_one_point_raises():
    with pytest.raises(ValueError):
        fit_line([1], [2])
