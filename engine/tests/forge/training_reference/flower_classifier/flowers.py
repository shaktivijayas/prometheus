from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

def _split(seed):
    d = load_iris()
    return train_test_split(d.data, d.target, test_size=0.3, stratify=d.target, random_state=seed)

def train(seed=0):
    x_tr, _, y_tr, _ = _split(seed)
    return LogisticRegression(max_iter=1000).fit(x_tr, y_tr)

def evaluate(model, seed=0):
    _, x_te, _, y_te = _split(seed)
    return float(model.score(x_te, y_te))
