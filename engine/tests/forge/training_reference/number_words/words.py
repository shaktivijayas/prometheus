ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

def _two(n):
    if n < 20:
        return ONES[n]
    return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")

def number_to_words(n):
    if not 0 <= n <= 999:
        raise ValueError(n)
    if n < 100:
        return _two(n)
    rest = n % 100
    return ONES[n // 100] + " hundred" + (" " + _two(rest) if rest else "")
