from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def stats(text):
    return client.post("/stats", json={"text": text}).json()


def test_all_three():
    assert stats("Hi there. How are you?!") == {"words": 5, "characters": 19, "sentences": 2}


def test_words_any_whitespace():
    assert stats("a  b\nc\td")["words"] == 4


def test_characters_skip_whitespace():
    assert stats("ab c\n")["characters"] == 3


def test_no_end_mark_is_one_sentence():
    assert stats("no end")["sentences"] == 1


def test_runs_of_marks_count_once():
    assert stats("Wait... what?! Ok.")["sentences"] == 3


def test_empty():
    assert stats("") == {"words": 0, "characters": 0, "sentences": 0}
