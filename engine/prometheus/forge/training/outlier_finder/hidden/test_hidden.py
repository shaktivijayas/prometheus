from outliers import iqr_outliers


def test_finds_both_extremes():
    assert iqr_outliers([10, 12, 11, 13, 12, 100, 11, -50]) == [5, 7]


def test_only_high():
    assert iqr_outliers([1, 2, 3, 4, 5, 6, 7, 50]) == [7]


def test_none():
    assert iqr_outliers([1, 2, 3, 4, 5]) == []


def test_fewer_than_four():
    assert iqr_outliers([1, 99]) == [] and iqr_outliers([1, 2, 300]) == []


def test_returns_indexes_in_order():
    assert iqr_outliers([-100, 5, 6, 5, 6, 5, 100]) == [0, 6]
