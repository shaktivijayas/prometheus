from knn import knn_predict

X = [[0, 0], [0, 1], [1, 0], [5, 5], [5, 6], [6, 5]]
Y = ["a", "a", "a", "b", "b", "b"]

def test_nearest_majority():
    assert knn_predict(X, Y, [0.2, 0.3]) == "a" and knn_predict(X, Y, [5.5, 5.5], k=3) == "b"

def test_label_tie_goes_to_smallest():
    assert knn_predict([[0], [2]], ["z", "y"], [1], k=2) == "y"
