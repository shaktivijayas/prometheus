import pytest

from words import number_to_words


def test_zero():
    assert number_to_words(0) == "zero"


def test_teen():
    assert number_to_words(13) == "thirteen"


def test_hyphenated_tens():
    assert number_to_words(21) == "twenty-one"


def test_round_tens():
    assert number_to_words(40) == "forty"


def test_hundred_and_ones():
    assert number_to_words(105) == "one hundred five"


def test_hundred_and_tens():
    assert number_to_words(340) == "three hundred forty"


def test_largest():
    assert number_to_words(999) == "nine hundred ninety-nine"


def test_1000_raises():
    with pytest.raises(ValueError):
        number_to_words(1000)


def test_negative_raises():
    with pytest.raises(ValueError):
        number_to_words(-1)
