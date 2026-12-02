from anagrams import group_anagrams


def test_groups_in_order():
    assert group_anagrams(["listen", "google", "Silent", "enlist", "elgoog", "cat"]) == [
        ["listen", "Silent", "enlist"], ["google", "elgoog"], ["cat"]]


def test_case_insensitive_spelling_kept():
    assert group_anagrams(["Tea", "eat"]) == [["Tea", "eat"]]


def test_no_anagrams():
    assert group_anagrams(["a", "b"]) == [["a"], ["b"]]


def test_group_order_by_first_word():
    assert group_anagrams(["b", "a", "b"]) == [["b", "b"], ["a"]]


def test_empty():
    assert group_anagrams([]) == []
