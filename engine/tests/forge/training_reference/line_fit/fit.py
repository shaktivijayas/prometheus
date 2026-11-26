import numpy as np

def fit_line(xs, ys):
    x, y = np.asarray(xs, float), np.asarray(ys, float)
    if len(x) < 2 or np.all(x == x[0]):
        raise ValueError("need two distinct xs")
    slope = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
    return float(slope), float(y.mean() - slope * x.mean())

def predict(model, x):
    return model[0] * x + model[1]
