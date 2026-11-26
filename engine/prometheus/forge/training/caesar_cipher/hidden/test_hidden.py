from cipher import decode, encode

def test_encode():
    assert encode("Hello, World!", 3) == "Khoor, Zruog!"
    assert encode("xyz", 3) == "abc"

def test_decode_and_big_shifts():
    assert decode(encode("Attack at dawn", 29), 29) == "Attack at dawn"
    assert encode("abc", -1) == "zab"
