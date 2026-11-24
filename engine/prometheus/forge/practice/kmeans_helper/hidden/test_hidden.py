from clusters import cluster

PTS = [[0, 0], [0.1, 0.2], [0.2, 0.1], [10, 10], [10.1, 9.9], [9.8, 10.2]]

def test_two_blobs():
    labels = list(cluster(PTS, 2, 0))
    assert len(labels) == 6
    assert len(set(labels[:3])) == 1 and len(set(labels[3:])) == 1 and labels[0] != labels[3]

def test_deterministic():
    assert list(cluster(PTS, 2, 1)) == list(cluster(PTS, 2, 1))
