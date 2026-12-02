import bot


class Fake:
    def __init__(self, answer):
        self.answer, self.seen = answer, []

    def complete(self, messages):
        self.seen.append(messages)
        return self.answer


def test_system_prompt_is_text():
    assert isinstance(bot.SYSTEM, str) and bot.SYSTEM.strip()


def test_answer_is_stripped():
    assert bot.reply([{"role": "user", "content": "hi"}], Fake("  hello \n")) == "hello"


def test_calls_client_once():
    c = Fake("ok")
    bot.reply([{"role": "user", "content": "hi"}], c)
    assert len(c.seen) == 1


def test_system_message_first():
    c = Fake("ok")
    bot.reply([{"role": "user", "content": "hi"}], c)
    assert c.seen[0][0] == {"role": "system", "content": bot.SYSTEM}


def test_history_follows_in_order():
    c = Fake("ok")
    hist = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}, {"role": "user", "content": "c"}]
    bot.reply(hist, c)
    assert c.seen[0][1:] == hist


def test_empty_answer_fallback():
    assert bot.reply([{"role": "user", "content": "?"}], Fake("")) == "Sorry, I have no answer."


def test_blank_answer_fallback():
    assert bot.reply([{"role": "user", "content": "?"}], Fake("   ")) == "Sorry, I have no answer."
