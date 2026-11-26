import math
import re
from collections import Counter

def top_keywords(docs, index, n):
    toks = [re.findall(r"[a-z]+", d.lower()) for d in docs]
    df = Counter(w for t in toks for w in set(t))
    counts = Counter(toks[index])
    total = len(toks[index]) or 1
    score = {w: c / total * math.log(len(docs) / df[w]) for w, c in counts.items()}
    return sorted(score, key=lambda w: (-score[w], w))[:n]
