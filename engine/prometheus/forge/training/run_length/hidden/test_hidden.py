from rle import decode, encode

def test_encode():
    assert encode("aaabcc") == "3a1b2c" and encode("") == ""

def test_decode_multi_digit():
    assert decode("12x1y") == "x" * 12 + "y"

def test_round_trip():
    s = "wwwwwwwwwwwwbbbaz"
    assert decode(encode(s)) == s
