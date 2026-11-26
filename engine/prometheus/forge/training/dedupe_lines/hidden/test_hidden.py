from dedupe import dedupe

def test_keeps_first_in_order():
    assert dedupe(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]

def test_ignore_case_and_whitespace():
    assert dedupe(["Apple", "apple ", "APPLE", "pear"], ignore_case=True) == ["Apple", "pear"]
    assert dedupe(["Apple", "apple"]) == ["Apple", "apple"]
