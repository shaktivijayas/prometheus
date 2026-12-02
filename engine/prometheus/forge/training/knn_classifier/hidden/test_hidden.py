from knn import knn_predict

X = [[0, 0], [0, 1], [1, 0], [5, 5], [5, 6], [6, 5]]
Y = ["a", "a", "a", "b", "b", "b"]


def test_near_first_group():
    assert knn_predict(X, Y, [0.2, 0.3]) == "a"


def test_near_second_group():
    assert knn_predict(X, Y, [5.5, 5.5], k=3) == "b"


def test_k_one():
    assert knn_predict(X, Y, [4.9, 5.1], k=1) == "b"


def test_majority_of_k():
    assert knn_predict([[0], [1], [2], [10]], [1, 0, 0, 1], [0.4], k=3) == 0


def test_label_tie_goes_to_smallest():
    assert knn_predict([[0], [2]], ["z", "y"], [1], k=2) == "y"


def test_distance_tie_keeps_earlier_point():
    assert knn_predict([[1], [-1], [5]], ["p", "q", "q"], [0], k=1) == "p"


def test_three_dimensions():
    assert knn_predict([[0, 0, 0], [9, 9, 9]], ["lo", "hi"], [8, 8, 9], k=1) == "hi"
