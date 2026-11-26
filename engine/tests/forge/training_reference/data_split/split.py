import random

def split(rows, test_fraction, seed):
    if not 0 <= test_fraction <= 1:
        raise ValueError("test_fraction must be in [0, 1]")
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    n = round(len(rows) * test_fraction)
    return shuffled[n:], shuffled[:n]
