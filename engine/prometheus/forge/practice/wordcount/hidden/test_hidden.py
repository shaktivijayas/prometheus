from wordcount import count_words, top_words

def test_count_words():
    assert count_words("a b  c") == 3
    assert count_words("") == 0

def test_top_words_counts_and_order():
    assert top_words("The cat the dog. THE cat!", 2) == [("the", 3), ("cat", 2)]

def test_top_words_ties_alphabetical():
    assert top_words("b a c", 2) == [("a", 1), ("b", 1)]
