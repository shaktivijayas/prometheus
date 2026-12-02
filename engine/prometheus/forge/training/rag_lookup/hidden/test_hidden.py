from rag import answer, retrieve

DOCS = ["Paris is the capital of France", "Bananas are yellow", "The capital of Spain is Madrid"]


class Fake:
    def __init__(self):
        self.seen = []

    def complete(self, messages):
        self.seen.append(messages)
        return " Madrid "


def test_retrieve_most_shared_words_first():
    assert retrieve("What is the capital of Spain?", DOCS) == [2, 0]


def test_retrieve_nothing_shared():
    assert retrieve("zebra", DOCS) == []


def test_retrieve_k_one():
    assert retrieve("yellow bananas", DOCS, k=1) == [1]


def test_retrieve_ignores_case():
    assert retrieve("MADRID", DOCS, k=1) == [2]


def test_answer_stripped():
    assert answer("capital of Spain?", DOCS, Fake()) == "Madrid"


def test_answer_calls_once():
    c = Fake()
    answer("capital of Spain?", DOCS, c)
    assert len(c.seen) == 1


def test_system_message_has_context():
    c = Fake()
    answer("capital of Spain?", DOCS, c)
    assert c.seen[0][0]["role"] == "system" and "Madrid" in c.seen[0][0]["content"]


def test_question_is_last_user_message():
    c = Fake()
    answer("capital of Spain?", DOCS, c)
    assert c.seen[0][-1] == {"role": "user", "content": "capital of Spain?"}
