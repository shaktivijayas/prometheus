from anagrams import group_anagrams

def test_groups_in_order():
    assert group_anagrams(["listen", "google", "Silent", "enlist", "elgoog", "cat"]) == [
        ["listen", "Silent", "enlist"], ["google", "elgoog"], ["cat"]]

def test_empty():
    assert group_anagrams([]) == []
