from palin import is_palindrome, longest_palindrome


def test_sentence_palindrome():
    assert is_palindrome("A man, a plan, a canal: Panama")


def test_not_palindrome():
    assert not is_palindrome("hello")


def test_empty_is_palindrome():
    assert is_palindrome("")


def test_digits_count():
    assert is_palindrome("12 21") and not is_palindrome("1 2 3")


def test_longest_odd():
    assert longest_palindrome("babad") == "bab"


def test_longest_even():
    assert longest_palindrome("cbbd") == "bb"


def test_longest_empty():
    assert longest_palindrome("") == ""


def test_longest_exactly_as_written():
    assert longest_palindrome("xAbAy") == "AbA"
