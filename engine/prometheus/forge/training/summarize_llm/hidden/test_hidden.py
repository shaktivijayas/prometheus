from summarize import summarize

class Fake:
    def __init__(self, answer):
        self.answer, self.seen = answer, []

    def complete(self, messages):
        self.seen.append(messages)
        return self.answer

def test_calls_once_with_text():
    c = Fake("  short version  ")
    assert summarize("a long text about cats", c) == "short version"
    assert len(c.seen) == 1 and c.seen[0][0]["role"] == "system"
    assert any("a long text about cats" in m["content"] for m in c.seen[0] if m["role"] == "user")

def test_cut_and_empty():
    assert summarize("x", Fake("one two three four"), max_words=2) == "one two"
    c = Fake("never")
    assert summarize("   ", c) == "" and c.seen == []
