import chromadb
from pathlib import Path
from sentence_transformers import SentenceTransformer


CHROMA_DIR = Path("data/chroma")
COLLECTION_NAME = "historical_bugs"


class HistoricalBugRetriever:
    """
    Retrieves historically similar bugs from ChromaDB
    using semantic similarity.
    """

    def __init__(self):
        self.embedding_model = SentenceTransformer(
            "all-MiniLM-L6-v2"
        )

        self.client = chromadb.PersistentClient(
            path=str(CHROMA_DIR)
        )

        self.collection = self.client.get_collection(
            name=COLLECTION_NAME
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict]:
        """
        Search ChromaDB for historically similar bugs.
        """

        query_embedding = self.embedding_model.encode(
            query
        ).tolist()

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
        )

        retrieved_bugs = []

        documents = results.get("documents", [[]])[0]
        ids = results.get("ids", [[]])[0]
        distances = results.get("distances", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]

        for index in range(len(documents)):
            retrieved_bugs.append(
                {
                    "bug_id": ids[index],
                    "text": documents[index],
                    "distance": distances[index],
                    "metadata": metadatas[index],
                }
            )

        return retrieved_bugs