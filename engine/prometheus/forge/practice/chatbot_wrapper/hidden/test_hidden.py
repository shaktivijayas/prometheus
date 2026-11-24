import bot

class Fake:
    def __init__(self, answer):
        self.answer, self.seen = answer, []

    def complete(self, messages):
        self.seen.append(messages)
        return self.answer

def test_passes_history_after_system():
    c = Fake("  hello  ")
    hist = [{"role": "user", "content": "hi"}]
    assert bot.reply(hist, c) == "hello"
    assert len(c.seen) == 1
    assert c.seen[0][0] == {"role": "system", "content": bot.SYSTEM} and c.seen[0][1:] == hist

def test_empty_answer_fallback():
    assert bot.reply([{"role": "user", "content": "?"}], Fake("   ")) == "Sorry, I have no answer."
