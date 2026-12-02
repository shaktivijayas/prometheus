from wordcount import count_words, top_words


def test_count_words():
    assert count_words("a b  c") == 3


def test_count_words_empty():
    assert count_words("") == 0


def test_count_words_only_whitespace():
    assert count_words("  \n\t ") == 0


def test_count_words_any_whitespace():
    assert count_words("one\ntwo\tthree four") == 4


def test_top_words_counts_and_order():
    assert top_words("The cat the dog. THE cat!", 2) == [("the", 3), ("cat", 2)]


def test_top_words_ties_alphabetical():
    assert top_words("b a c", 2) == [("a", 1), ("b", 1)]


def test_top_words_strips_punctuation_and_case():
    assert top_words("Hi! hi, HI.", 1) == [("hi", 3)]


def test_top_words_n_larger_than_vocabulary():
    assert top_words("a a b", 5) == [("a", 2), ("b", 1)]
