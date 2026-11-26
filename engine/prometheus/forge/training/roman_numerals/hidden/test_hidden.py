import pytest
from roman import from_roman, to_roman

def test_to_roman():
    assert to_roman(4) == "IV" and to_roman(1994) == "MCMXCIV" and to_roman(3999) == "MMMCMXCIX"

def test_round_trip():
    assert all(from_roman(to_roman(n)) == n for n in range(1, 400))

def test_range():
    with pytest.raises(ValueError):
        to_roman(0)
