import re
from itertools import groupby

def encode(s):
    return "".join(f"{len(list(g))}{ch}" for ch, g in groupby(s))

def decode(s):
    return "".join(ch * int(n) for n, ch in re.findall(r"(\d+)(\D)", s))
