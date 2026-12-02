import pytest

from roman import from_roman, to_roman


def test_four():
    assert to_roman(4) == "IV"


def test_1994():
    assert to_roman(1994) == "MCMXCIV"


def test_largest():
    assert to_roman(3999) == "MMMCMXCIX"


def test_one():
    assert to_roman(1) == "I"


def test_from_roman():
    assert from_roman("MCMXCIV") == 1994 and from_roman("IX") == 9


def test_round_trip():
    assert all(from_roman(to_roman(n)) == n for n in range(1, 400))


def test_zero_raises():
    with pytest.raises(ValueError):
        to_roman(0)


def test_4000_raises():
    with pytest.raises(ValueError):
        to_roman(4000)
