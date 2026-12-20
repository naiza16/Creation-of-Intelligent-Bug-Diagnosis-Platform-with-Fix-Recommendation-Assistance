
from collections import Counter

import chromadb
import numpy as np
from pathlib import Path
from sklearn.cluster import MiniBatchKMeans


CHROMA_DIR = Path("data/chroma")
COLLECTION_NAME = "historical_bugs"


def get_bug_clusters(
    n_clusters: int = 5,
    sample_size: int = 5000,
    batch_size: int = 500,
) -> dict:
    """
    Generate embedding-based clusters from historical bugs.

    Uses existing ChromaDB embeddings.
    Does not modify the original collection.
    """

    if n_clusters < 2:
        raise ValueError("n_clusters must be at least 2.")

    if sample_size < n_clusters:
        raise ValueError(
            "sample_size must be greater than or equal to n_clusters."
        )

    client = chromadb.PersistentClient(
        path=str(CHROMA_DIR)
    )

    collection = client.get_collection(
        name=COLLECTION_NAME
    )

    total_records = collection.count()

    if total_records < n_clusters:
        raise ValueError(
            "Not enough historical records for clustering."
        )

    sample_size = min(sample_size, total_records)

    # Fetch existing embeddings without regenerating them.
    records = collection.get(
        limit=sample_size,
        include=[
            "embeddings",
            "metadatas",
        ],
    )

    embeddings = records.get("embeddings")
    metadatas = records.get("metadatas") or []
    bug_ids = records.get("ids") or []

    if embeddings is None or len(embeddings) == 0:
        raise ValueError(
            "No embeddings found in ChromaDB."
        )

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32,
    )

    if len(embeddings) < n_clusters:
        raise ValueError(
            "Insufficient embeddings for clustering."
        )

    # MiniBatchKMeans is more memory-efficient for large datasets.
    model = MiniBatchKMeans(
        n_clusters=n_clusters,
        random_state=42,
        batch_size=batch_size,
        n_init=3,
    )

    labels = model.fit_predict(embeddings)

    cluster_results = []

    for cluster_id in range(n_clusters):

        indices = np.where(labels == cluster_id)[0]

        component_counter = Counter()
        severity_counter = Counter()
        sample_bug_ids = []

        for index in indices:

            metadata = metadatas[index] or {}

            component = metadata.get(
                "component",
                "Unknown",
            )

            severity = metadata.get(
                "severity",
                "Unknown",
            )

            component_counter[str(component)] += 1
            severity_counter[str(severity)] += 1

            if len(sample_bug_ids) < 10:
                sample_bug_ids.append(
                    bug_ids[index]
                )

        cluster_results.append(
            {
                "cluster_id": int(cluster_id),
                "bug_count": int(len(indices)),
                "top_components": [
                    {
                        "name": name,
                        "count": count,
                    }
                    for name, count in (
                        component_counter.most_common(5)
                    )
                ],
                "severity_distribution": [
                    {
                        "name": name,
                        "count": count,
                    }
                    for name, count in (
                        severity_counter.most_common()
                    )
                ],
                "sample_bug_ids": sample_bug_ids,
            }
        )

    cluster_results.sort(
        key=lambda item: item["bug_count"],
        reverse=True,
    )

    return {
        "status": "success",
        "method": "MiniBatchKMeans",
        "embedding_model": "all-MiniLM-L6-v2",
        "total_historical_records": total_records,
        "sampled_records": len(embeddings),
        "number_of_clusters": n_clusters,
        "clusters": cluster_results,
    }
