def transpose(m):
    return [list(r) for r in zip(*m)]

def multiply(a, b):
    if not a or len(a[0]) != len(b):
        raise ValueError("shape mismatch")
    cols = transpose(b)
    return [[sum(x * y for x, y in zip(row, col)) for col in cols] for row in a]
