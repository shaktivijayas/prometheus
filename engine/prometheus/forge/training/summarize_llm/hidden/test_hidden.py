from summarize import summarize


class Fake:
    def __init__(self, answer):
        self.answer, self.seen = answer, []

    def complete(self, messages):
        self.seen.append(messages)
        return self.answer


def test_returns_stripped_answer():
    assert summarize("a long text about cats", Fake("  short version  ")) == "short version"


def test_calls_once():
    c = Fake("ok")
    summarize("some text", c)
    assert len(c.seen) == 1


def test_system_message_first():
    c = Fake("ok")
    summarize("some text", c)
    assert c.seen[0][0]["role"] == "system"


def test_user_message_has_text():
    c = Fake("ok")
    summarize("a long text about cats", c)
    assert any("a long text about cats" in m["content"] for m in c.seen[0] if m["role"] == "user")


def test_cut_to_max_words():
    assert summarize("x", Fake("one two three four"), max_words=2) == "one two"


def test_default_limit_50():
    assert len(summarize("x", Fake("w " * 80)).split()) == 50


def test_empty_text_skips_model():
    c = Fake("never")
    assert summarize("   ", c) == "" and c.seen == []
