from sentiment import score

def test_polarity():
    assert score("I love this, it is great") > 0
    assert score("terrible, I hate it") < 0
    assert score("") == 0

def test_bounds():
    assert -1 <= score("bad " * 50) <= 1 and -1 <= score("good great love " * 50) <= 1
