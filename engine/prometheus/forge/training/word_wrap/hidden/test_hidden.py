from wrap import wrap


def test_wraps_between_words():
    assert wrap("the quick brown fox jumps", 10) == ["the quick", "brown fox", "jumps"]


def test_line_exactly_width():
    assert wrap("abc def", 7) == ["abc def"]


def test_long_word_alone():
    assert wrap("a extraordinarily b", 5) == ["a", "extraordinarily", "b"]


def test_runs_of_whitespace():
    assert wrap("a   b\n\nc", 10) == ["a b c"]


def test_only_spaces():
    assert wrap("   ", 5) == []


def test_empty():
    assert wrap("", 5) == []


def test_lines_never_too_long():
    text = "lorem ipsum dolor sit amet consectetur adipiscing elit sed do"
    assert all(len(line) <= 12 for line in wrap(text, 12)) and " ".join(wrap(text, 12)) == text
