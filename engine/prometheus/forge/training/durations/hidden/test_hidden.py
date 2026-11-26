import pytest
from duration import format_duration, parse_duration

def test_parse():
    assert parse_duration("1h30m") == 5400 and parse_duration("45s") == 45 and parse_duration("2h5s") == 7205

def test_format():
    assert format_duration(5400) == "1h30m" and format_duration(7205) == "2h5s" and format_duration(0) == "0s"

def test_bad():
    for bad in ("", "5x", "30m1h", "h"):
        with pytest.raises(ValueError):
            parse_duration(bad)
