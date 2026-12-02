from dedupe import dedupe


def test_keeps_first_in_order():
    assert dedupe(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]


def test_case_matters_by_default():
    assert dedupe(["Apple", "apple"]) == ["Apple", "apple"]


def test_ignore_case():
    assert dedupe(["Apple", "apple ", "APPLE", "pear"], ignore_case=True) == ["Apple", "pear"]


def test_whitespace_ignored_when_comparing():
    assert dedupe(["a", " a", "a  "]) == ["a"]


def test_first_spelling_kept():
    assert dedupe([" x ", "x"]) == [" x "]


def test_empty():
    assert dedupe([]) == []
