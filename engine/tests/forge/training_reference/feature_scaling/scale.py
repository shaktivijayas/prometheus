import statistics

def minmax(values):
    if not values:
        return []
    lo, hi = min(values), max(values)
    return [0.0] * len(values) if hi == lo else [(v - lo) / (hi - lo) for v in values]

def zscore(values):
    if not values:
        return []
    mu, sd = statistics.fmean(values), statistics.pstdev(values)
    return [0.0] * len(values) if sd == 0 else [(v - mu) / sd for v in values]
