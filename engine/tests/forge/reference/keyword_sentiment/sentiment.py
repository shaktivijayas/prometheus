import re

POS = {"good", "great", "love", "happy", "excellent", "nice", "wonderful"}
NEG = {"bad", "terrible", "hate", "awful", "sad", "poor", "horrible"}


def score(text):
    words = re.findall(r"[a-z']+", text.lower())
    hits = sum(w in POS for w in words) - sum(w in NEG for w in words)
    counted = sum(w in POS or w in NEG for w in words)
    return hits / counted if counted else 0.0
