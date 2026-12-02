from cipher import decode, encode


def test_encode_keeps_case_and_punctuation():
    assert encode("Hello, World!", 3) == "Khoor, Zruog!"


def test_wraps():
    assert encode("xyz", 3) == "abc"


def test_wraps_upper():
    assert encode("XYZ", 3) == "ABC"


def test_negative_shift():
    assert encode("abc", -1) == "zab"


def test_shift_over_26():
    assert encode("abc", 27) == "bcd"


def test_decode():
    assert decode("Khoor", 3) == "Hello"


def test_round_trip_big_shift():
    assert decode(encode("Attack at dawn", 29), 29) == "Attack at dawn"


def test_digits_unchanged():
    assert encode("a1 2b", 1) == "b1 2c"
