import chromadb
from sentence_transformers import SentenceTransformer


CHROMA_DIR = "data/chroma"
COLLECTION_NAME = "historical_bugs"


def main():
    print("Loading embedding model...")

    model = SentenceTransformer("all-MiniLM-L6-v2")

    print("Connecting to ChromaDB...")

    client = chromadb.PersistentClient(
        path=CHROMA_DIR
    )

    collection = client.get_collection(
        name=COLLECTION_NAME
    )

    query = "Login API returns 500 error because of database connection timeout"

    print()
    print(f"Search query: {query}")
    print()

    print("Generating query embedding...")

    query_embedding = model.encode(query).tolist()

    print("Searching similar bugs...")

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=5,
    )

    print()
    print("Top similar historical bugs:")
    print("=" * 60)

    for i, document in enumerate(results["documents"][0], start=1):
        metadata = results["metadatas"][0][i - 1]
        distance = results["distances"][0][i - 1]

        print(f"\n{i}.")
        print(f"Distance: {distance}")
        print(f"Metadata: {metadata}")
        print(f"Bug:")
        print(document)


if __name__ == "__main__":
    main()