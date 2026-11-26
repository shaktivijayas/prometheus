def moving_average(xs, window):
    if window < 1:
        raise ValueError("window must be >= 1")
    return [sum(xs[i:i + window]) / window for i in range(len(xs) - window + 1)]

def ema(xs, alpha):
    if not 0 < alpha <= 1:
        raise ValueError("alpha must be in (0, 1]")
    out = []
    for x in xs:
        out.append(x if not out else alpha * x + (1 - alpha) * out[-1])
    return out
