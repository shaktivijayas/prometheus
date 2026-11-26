Write a Python module `split.py` with `split(rows, test_fraction, seed) -> tuple[list, list]` that shuffles a copy
of `rows` with `random.Random(seed)` and returns `(train, test)`, where test has `round(len(rows) * test_fraction)`
rows. The same seed gives the same split, every row lands in exactly one part, and `rows` is not modified.
`test_fraction` outside [0, 1] raises `ValueError`.
