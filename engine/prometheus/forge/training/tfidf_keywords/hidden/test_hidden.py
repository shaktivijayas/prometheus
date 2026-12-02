from keywords import top_keywords

DOCS = ["the cat sat on the mat", "the dog sat on the log", "the cat chased the dog"]


def test_distinctive_word_first():
    assert top_keywords(DOCS, 0, 1) == ["mat"]


def test_ties_alphabetical():
    assert top_keywords(DOCS, 1, 2) == ["log", "dog"]


def test_common_word_scores_lowest():
    assert top_keywords(DOCS, 2, 4)[-1] == "the"


def test_returns_n_words():
    assert len(top_keywords(DOCS, 0, 3)) == 3


def test_lowercase_letters_only():
    docs = ["Apple, apple! pie", "pie crust"]
    assert top_keywords(docs, 0, 1) == ["apple"]
