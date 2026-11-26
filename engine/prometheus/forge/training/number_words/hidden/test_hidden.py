import pytest
from words import number_to_words

def test_small():
    assert number_to_words(0) == "zero" and number_to_words(13) == "thirteen" and number_to_words(21) == "twenty-one"

def test_hundreds():
    assert number_to_words(105) == "one hundred five" and number_to_words(340) == "three hundred forty"
    assert number_to_words(999) == "nine hundred ninety-nine"

def test_range():
    with pytest.raises(ValueError):
        number_to_words(1000)
