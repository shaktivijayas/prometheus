Write a Python module `fit.py` with `fit_line(xs, ys) -> tuple[float, float]` returning `(slope, intercept)` of the
least-squares line (numpy allowed), and `predict(model, x) -> float` where `model` is that tuple. Fewer than two
points, or all xs equal, raises `ValueError`.
