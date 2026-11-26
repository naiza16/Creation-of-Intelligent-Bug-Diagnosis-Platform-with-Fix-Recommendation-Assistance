import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


INPUT_FILE = Path("data/processed/bugs_for_embedding.json")
CHROMA_DIR = Path("data/chroma")
COLLECTION_NAME = "historical_bugs"

BATCH_SIZE = 1000


def main():
    print("Loading embedding model...")

    model = SentenceTransformer("all-MiniLM-L6-v2")

    print("Connecting to ChromaDB...")

    client = chromadb.PersistentClient(
        path=str(CHROMA_DIR)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME
    )

    print("Loading prepared bug data...")

    with INPUT_FILE.open("r", encoding="utf-8") as file:
        bugs = json.load(file)

    total_bugs = len(bugs)

    print(f"Total bugs available: {total_bugs}")
    print(f"Existing vectors in ChromaDB: {collection.count()}")
    print(f"Batch size: {BATCH_SIZE}")

    for start in range(0, total_bugs, BATCH_SIZE):

        end = min(start + BATCH_SIZE, total_bugs)

        batch = bugs[start:end]

        print()
        print(f"Processing bugs {start + 1} - {end}...")

        texts = [bug["text"] for bug in batch]
        ids = [bug["bug_id"] for bug in batch]

        metadatas = []

        for bug in batch:
            metadata = {}

            for key, value in bug["metadata"].items():
                if value is not None:
                    metadata[key] = value

            metadatas.append(metadata)

        print("Generating embeddings...")

        embeddings = model.encode(
            texts,
            show_progress_bar=True,
        ).tolist()

        print("Storing embeddings...")

        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )

        print(
            f"Batch complete. "
            f"Vectors currently stored: {collection.count()}"
        )

    print()
    print("=" * 60)
    print("FULL VECTOR STORE CREATION COMPLETE")
    print("=" * 60)
    print(f"Total vectors stored: {collection.count()}")
    print(f"ChromaDB location: {CHROMA_DIR}")


if __name__ == "__main__":
    main()