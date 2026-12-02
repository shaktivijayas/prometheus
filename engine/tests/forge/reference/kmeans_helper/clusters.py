from sklearn.cluster import KMeans


def cluster(points, k, seed):
    return [int(x) for x in KMeans(n_clusters=k, random_state=seed, n_init=10).fit_predict(points)]
