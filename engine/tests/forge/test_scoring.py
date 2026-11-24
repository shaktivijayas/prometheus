import pytest

from prometheus.forge.scoring import score_attempt


def test_score_bounds_and_weights():
    assert score_attempt(True, 1, 1, 0, 0) == pytest.approx(1.0)
    assert score_attempt(False, 0, 0, 5, 1800) == 0.0
    assert score_attempt(True, 0, 2, 0, 0) == pytest.approx(0.55)
    assert score_attempt(True, 1, 2, 5, 0) == pytest.approx(0.35 + 0.225)
    assert score_attempt(True, 1, 1, 0, 3600) == pytest.approx(0.95)  # time penalty capped at 0.05


def test_rating_weighs_heavily():
    assert score_attempt(True, 1, 1, 0, 0, rating=-1) == pytest.approx(0.5)
    assert score_attempt(False, 0, 0, 5, 1800, rating=1) == pytest.approx(0.475)  # base -0.05 is clamped only at the end
    assert score_attempt(True, 0, 2, 0, 0, rating=1) == pytest.approx(0.775)
