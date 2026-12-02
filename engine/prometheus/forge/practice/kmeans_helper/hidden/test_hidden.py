from clusters import cluster

PTS = [[0, 0], [0.1, 0.2], [0.2, 0.1], [10, 10], [10.1, 9.9], [9.8, 10.2]]
THREE = [[0, 0], [0.2, 0.1], [10, 0], [10.1, 0.2], [0, 10], [0.2, 10.1]]


def test_one_label_per_point():
    assert len(list(cluster(PTS, 2, 0))) == 6


def test_labels_are_integers_below_k():
    labels = list(cluster(PTS, 2, 0))
    assert all(int(x) == x and 0 <= int(x) < 2 for x in labels)


def test_two_blobs():
    labels = list(cluster(PTS, 2, 0))
    assert len(set(labels[:3])) == 1 and len(set(labels[3:])) == 1 and labels[0] != labels[3]


def test_three_blobs():
    labels = list(cluster(THREE, 3, 0))
    assert labels[0] == labels[1] and labels[2] == labels[3] and labels[4] == labels[5]
    assert len({labels[0], labels[2], labels[4]}) == 3


def test_deterministic():
    assert list(cluster(PTS, 2, 1)) == list(cluster(PTS, 2, 1))
