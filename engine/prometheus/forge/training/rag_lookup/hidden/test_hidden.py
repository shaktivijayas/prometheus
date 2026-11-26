from rag import answer, retrieve

DOCS = ["Paris is the capital of France", "Bananas are yellow", "The capital of Spain is Madrid"]

class Fake:
    def __init__(self):
        self.seen = []

    def complete(self, messages):
        self.seen.append(messages)
        return " Madrid "

def test_retrieve():
    assert retrieve("What is the capital of Spain?", DOCS) == [2, 0]
    assert retrieve("zebra", DOCS) == []

def test_answer_uses_context():
    c = Fake()
    assert answer("capital of Spain?", DOCS, c) == "Madrid"
    msgs = c.seen[0]
    assert "Madrid" in msgs[0]["content"] and msgs[-1] == {"role": "user", "content": "capital of Spain?"}
