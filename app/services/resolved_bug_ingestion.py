from pathlib import Path
from datetime import datetime, timezone

import chromadb
from sentence_transformers import SentenceTransformer


# Reuse the existing historical knowledge base.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CHROMA_DIR = PROJECT_ROOT / "data" / "chroma"
COLLECTION_NAME = "historical_bugs"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# Reuse the distance threshold from the existing duplicate detector.
# ChromaDB L2 distance: lower values indicate closer vectors.
DUPLICATE_DISTANCE_THRESHOLD = 1.05
DUPLICATE_SEARCH_TOP_K = 5

_embedding_model = None
_chroma_collection = None


def get_embedding_model():
    """Load the existing embedding model only when required."""
    global _embedding_model

    if _embedding_model is None:
        _embedding_model = SentenceTransformer(
            EMBEDDING_MODEL_NAME
        )

    return _embedding_model


def get_chroma_collection():
    """Connect to the existing persistent ChromaDB collection."""
    global _chroma_collection

    if _chroma_collection is None:
        client = chromadb.PersistentClient(
            path=str(CHROMA_DIR)
        )

        _chroma_collection = client.get_or_create_collection(
            name=COLLECTION_NAME
        )

    return _chroma_collection


def find_semantic_duplicate(
    collection,
    embedding: list[float],
    current_bug_id: str,
) -> dict | None:
    """Return the closest matching vector, excluding this bug's own ID."""

    collection_count = collection.count()

    if collection_count == 0:
        return None

    # Request one extra result so excluding this bug's own ID does not
    # reduce the number of other candidates considered.
    n_results = min(DUPLICATE_SEARCH_TOP_K + 1, collection_count)

    results = collection.query(
        query_embeddings=[embedding],
        n_results=n_results,
        include=["distances", "metadatas"],
    )

    ids = results.get("ids", [[]])[0]
    distances = results.get("distances", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    candidates = []

    for vector_id, distance, metadata in zip(ids, distances, metadatas):
        # Allow repeated ingestion of the same database bug to reach upsert.
        if vector_id == current_bug_id:
            continue

        if distance is None:
            continue

        if float(distance) <= DUPLICATE_DISTANCE_THRESHOLD:
            candidates.append({
                "bug_id": vector_id,
                "distance": float(distance),
                "metadata": metadata or {},
            })

    if not candidates:
        return None

    return min(candidates, key=lambda item: item["distance"])


def ingest_resolved_bug(
    bug,
    resolution: str,
    root_cause: str,
    fix: str,
    confirmed_resolved: bool,
) -> dict:
    """Validate and add a human-confirmed resolved bug to ChromaDB.

    Similar records with different IDs are flagged for human review.
    They are not automatically inserted, deleted, or overwritten.
    """

    if confirmed_resolved is not True:
        raise ValueError(
            "Human confirmation is required before ingestion."
        )

    required_fields = {
        "resolution": resolution,
        "root_cause": root_cause,
        "fix": fix,
    }

    for field_name, value in required_fields.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"{field_name} cannot be empty."
            )

    if not isinstance(bug.title, str) or not bug.title.strip():
        raise ValueError("Bug title cannot be empty.")

    if not isinstance(bug.description, str) or not bug.description.strip():
        raise ValueError("Bug description cannot be empty.")

    if not isinstance(bug.component, str) or not bug.component.strip():
        raise ValueError("Bug component cannot be empty.")

    bug_id = f"submitted-{bug.id}"
    timestamp = datetime.now(timezone.utc).isoformat()

    document = f"""Title: {bug.title}

Description:
{bug.description}

Component: {bug.component.strip()}

Severity: {bug.severity or "Unknown"}

Priority: {bug.priority or "Unknown"}

Confirmed Resolution:
{resolution.strip()}

Root Cause:
{root_cause.strip()}

Verified Fix:
{fix.strip()}
"""

    metadata = {
        "source": "submitted_bug",
        "database_bug_id": str(bug.id),
        "title": bug.title,
        "component": bug.component.strip(),
        "severity": bug.severity or "Unknown",
        "priority": bug.priority or "Unknown",
        "resolution": resolution.strip(),
        "root_cause": root_cause.strip(),
        "fix": fix.strip(),
        "status": "RESOLVED",
        "timestamp": timestamp,
    }

    model = get_embedding_model()
    collection = get_chroma_collection()

    embedding = model.encode(document).tolist()

    duplicate = find_semantic_duplicate(
        collection=collection,
        embedding=embedding,
        current_bug_id=bug_id,
    )

    if duplicate:
        return {
            "message": (
                "A similar bug already exists in the historical "
                "knowledge base. Manual review required."
            ),
            "duplicate_detected": True,
            "duplicate_bug_id": duplicate["bug_id"],
            "duplicate_distance": duplicate["distance"],
            "duplicate_threshold": DUPLICATE_DISTANCE_THRESHOLD,
            "duplicate_metadata": duplicate["metadata"],
            "bug_id": bug_id,
            "timestamp": timestamp,
            "collection_count": collection.count(),
        }

    # Stable ID ensures repeated ingestion of the same bug updates its
    # existing vector rather than creating another vector record.
    collection.upsert(
        ids=[bug_id],
        documents=[document],
        embeddings=[embedding],
        metadatas=[metadata],
    )

    return {
        "message": "Resolved bug added to the historical knowledge base.",
        "duplicate_detected": False,
        "bug_id": bug_id,
        "timestamp": timestamp,
        "collection_count": collection.count(),
    }


