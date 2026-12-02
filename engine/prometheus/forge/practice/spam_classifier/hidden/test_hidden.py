from spam import predict, train

SPAM = ["win money now", "free prize claim now", "cheap pills win", "claim your free money", "win a free prize"]
HAM = ["lunch at noon", "meeting notes attached", "see you at the game", "project update today", "call me later"]


def model():
    return train(SPAM + HAM, [1] * 5 + [0] * 5)


def test_learns_obvious_spam():
    assert list(predict(model(), ["free money prize", "notes from the meeting"])) == [1, 0]


def test_one_label_per_text():
    out = list(predict(model(), ["win now", "lunch today", "free prize", "see you"]))
    assert len(out) == 4 and all(int(x) in (0, 1) and int(x) == x for x in out)


def test_spam_words():
    assert list(predict(model(), ["claim free money now"])) == [1]


def test_normal_words():
    assert list(predict(model(), ["project meeting at noon"])) == [0]
