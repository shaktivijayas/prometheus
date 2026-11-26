from keywords import top_keywords

DOCS = ["the cat sat on the mat", "the dog sat on the log", "the cat chased the dog"]

def test_distinctive_words_first():
    assert top_keywords(DOCS, 0, 1) == ["mat"]
    assert top_keywords(DOCS, 1, 2) == ["log", "dog"]

def test_common_word_scores_lowest():
    assert top_keywords(DOCS, 2, 4)[-1] == "the"
