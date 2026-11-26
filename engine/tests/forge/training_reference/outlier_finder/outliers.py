import numpy as np

def iqr_outliers(xs):
    if len(xs) < 4:
        return []
    q1, q3 = np.percentile(xs, [25, 75])
    lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
    return [i for i, x in enumerate(xs) if x < lo or x > hi]
