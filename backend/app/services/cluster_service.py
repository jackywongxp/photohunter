import numpy as np
from sklearn.cluster import AgglomerativeClustering

from app.config import get_settings


def cluster_embeddings(
    embeddings: list[np.ndarray],
    distance_threshold: float | None = None,
    min_cluster_size: int | None = None,
) -> list[int | None]:
    """Return cluster label per embedding; None = unknown (singleton or noise)."""
    settings = get_settings()
    threshold = distance_threshold or settings.cluster_distance
    min_size = min_cluster_size or settings.min_cluster_size

    if not embeddings:
        return []

    matrix = np.stack(embeddings)
    n = len(matrix)
    if n == 1:
        return [None]

    clustering = AgglomerativeClustering(
        n_clusters=None,
        metric="cosine",
        linkage="average",
        distance_threshold=threshold,
    )
    labels = clustering.fit_predict(matrix)

    counts: dict[int, int] = {}
    for label in labels:
        counts[int(label)] = counts.get(int(label), 0) + 1

    result: list[int | None] = []
    for label in labels:
        if counts[int(label)] >= min_size:
            result.append(int(label))
        else:
            result.append(None)
    return result
