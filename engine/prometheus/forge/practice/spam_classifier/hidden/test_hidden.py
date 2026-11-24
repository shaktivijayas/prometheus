from spam import predict, train

SPAM = ["win money now", "free prize claim now", "cheap pills win", "claim your free money", "win a free prize"]
HAM = ["lunch at noon", "meeting notes attached", "see you at the game", "project update today", "call me later"]

def test_learns_obvious_spam():
    model = train(SPAM + HAM, [1] * 5 + [0] * 5)
    assert list(predict(model, ["free money prize", "notes from the meeting"])) == [1, 0]
