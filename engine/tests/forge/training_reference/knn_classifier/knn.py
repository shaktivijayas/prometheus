import math
from collections import Counter

def knn_predict(train_x, train_y, point, k=3):
    order = sorted(range(len(train_x)), key=lambda i: (math.dist(train_x[i], point), i))[:k]
    votes = Counter(train_y[i] for i in order)
    top = max(votes.values())
    return min(label for label, n in votes.items() if n == top)
