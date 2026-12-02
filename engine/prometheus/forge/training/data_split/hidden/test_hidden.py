import pytest

from split import split


def test_test_size():
    assert len(split(list(range(20)), 0.25, 1)[1]) == 5


def test_test_size_rounded():
    assert len(split(list(range(10)), 0.33, 0)[1]) == 3


def test_every_row_once():
    train, test = split(list(range(20)), 0.25, 1)
    assert sorted(train + test) == list(range(20))


def test_input_not_modified():
    rows = list(range(20))
    split(rows, 0.25, 1)
    assert rows == list(range(20))


def test_repeatable():
    assert split(list(range(10)), 0.3, 7) == split(list(range(10)), 0.3, 7)


def test_shuffles():
    train, test = split(list(range(50)), 0.2, 3)
    assert train + test != list(range(50))


def test_bad_fraction_high():
    with pytest.raises(ValueError):
        split([1, 2], 1.5, 0)


def test_bad_fraction_negative():
    with pytest.raises(ValueError):
        split([1, 2], -0.1, 0)
