from rle import decode, encode


def test_encode():
    assert encode("aaabcc") == "3a1b2c"


def test_encode_empty():
    assert encode("") == ""


def test_encode_long_run():
    assert encode("x" * 12) == "12x"


def test_decode():
    assert decode("3a1b2c") == "aaabcc"


def test_decode_multi_digit():
    assert decode("12x1y") == "x" * 12 + "y"


def test_decode_empty():
    assert decode("") == ""


def test_round_trip():
    s = "wwwwwwwwwwwwbbbaz"
    assert decode(encode(s)) == s
