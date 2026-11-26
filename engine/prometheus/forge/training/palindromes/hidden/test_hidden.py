from palin import is_palindrome, longest_palindrome

def test_is_palindrome():
    assert is_palindrome("A man, a plan, a canal: Panama")
    assert not is_palindrome("hello") and is_palindrome("")

def test_longest():
    assert longest_palindrome("babad") == "bab"
    assert longest_palindrome("cbbd") == "bb" and longest_palindrome("") == ""
