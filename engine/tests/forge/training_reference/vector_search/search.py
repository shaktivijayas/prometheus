import math

def cosine(a, b):
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)

def top_k(query, vectors, k):
    return sorted(range(len(vectors)), key=lambda i: (-round(cosine(query, vectors[i]), 12), i))[:k]
