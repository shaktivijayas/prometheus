from flowers import evaluate, train

def test_accuracy():
    m = train(0)
    assert evaluate(m, 0) >= 0.9

def test_predicts_species_ids():
    from sklearn.datasets import load_iris
    preds = train(1).predict(load_iris().data[:5])
    assert set(preds) <= {0, 1, 2}
