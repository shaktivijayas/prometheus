Write a Python module `smooth.py` with `moving_average(xs, window) -> list[float]` (the mean of each full window,
so the result has `len(xs) - window + 1` values; `[]` if the window is longer than the data) and
`ema(xs, alpha) -> list[float]`, the exponential moving average starting from `xs[0]`. A window below 1 or an
alpha outside (0, 1] raises `ValueError`.
