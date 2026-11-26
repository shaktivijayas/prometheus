import pytest
from split import split

def test_sizes_and_cover():
    rows = list(range(20))
    train, test = split(rows, 0.25, 1)
    assert len(test) == 5 and sorted(train + test) == rows and rows == list(range(20))

def test_repeatable():
    assert split(list(range(10)), 0.3, 7) == split(list(range(10)), 0.3, 7)

def test_bad_fraction():
    with pytest.raises(ValueError):
        split([1, 2], 1.5, 0)
