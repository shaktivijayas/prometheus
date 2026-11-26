from outliers import iqr_outliers

def test_finds_extremes():
    assert iqr_outliers([10, 12, 11, 13, 12, 100, 11, -50]) == [5, 7]

def test_none():
    assert iqr_outliers([1, 2, 3, 4, 5]) == [] and iqr_outliers([1, 99]) == []
