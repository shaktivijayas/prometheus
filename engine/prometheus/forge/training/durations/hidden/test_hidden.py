import pytest

from duration import format_duration, parse_duration


def test_parse_hours_minutes():
    assert parse_duration("1h30m") == 5400


def test_parse_seconds():
    assert parse_duration("45s") == 45


def test_parse_skips_a_unit():
    assert parse_duration("2h5s") == 7205


def test_format_hours_minutes():
    assert format_duration(5400) == "1h30m"


def test_format_skips_zero_units():
    assert format_duration(7205) == "2h5s"


def test_format_zero():
    assert format_duration(0) == "0s"


def test_round_trip():
    assert all(parse_duration(format_duration(n)) == n for n in (1, 59, 60, 61, 3600, 3661, 86399))


@pytest.mark.parametrize("bad", ["", "5x", "30m1h", "h"])
def test_bad(bad):
    with pytest.raises(ValueError):
        parse_duration(bad)
