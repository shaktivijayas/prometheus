from sentiment import score


def test_positive():
    assert score("I love this, it is great") > 0


def test_negative():
    assert score("terrible, I hate it") < 0


def test_empty_is_zero():
    assert score("") == 0


def test_neutral_is_zero():
    assert score("the table is in the room") == 0


def test_upper_bound():
    assert -1 <= score("good great love " * 50) <= 1


def test_lower_bound():
    assert -1 <= score("bad " * 50) <= 1
