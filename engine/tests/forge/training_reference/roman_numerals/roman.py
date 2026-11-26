VALS = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]

def to_roman(n):
    if not 1 <= n <= 3999:
        raise ValueError(n)
    out = ""
    for v, s in VALS:
        while n >= v:
            out, n = out + s, n - v
    return out

def from_roman(s):
    total, i = 0, 0
    for v, sym in VALS:
        while s.startswith(sym, i):
            total, i = total + v, i + len(sym)
    return total
