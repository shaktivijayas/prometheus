import pytest
from fit import fit_line, predict

def test_exact_line():
    m = fit_line([0, 1, 2, 3], [1, 3, 5, 7])
    assert m[0] == pytest.approx(2) and m[1] == pytest.approx(1) and predict(m, 10) == pytest.approx(21)

def test_noisy_and_bad():
    s, b = fit_line([1, 2, 3, 4], [2.1, 3.9, 6.2, 7.8])
    assert s == pytest.approx(1.94, abs=0.01)
    with pytest.raises(ValueError):
        fit_line([1, 1], [2, 3])
