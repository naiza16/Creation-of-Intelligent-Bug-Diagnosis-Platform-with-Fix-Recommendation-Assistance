from sentence_transformers import SentenceTransformer


def main():
    print("Loading embedding model...")

    model = SentenceTransformer("all-MiniLM-L6-v2")

    texts = [
        "Login API returns 500 internal server error",
        "Database connection timeout while logging in",
    ]

    print("Generating embeddings...")

    embeddings = model.encode(texts)

    print(f"Number of embeddings: {len(embeddings)}")
    print(f"Embedding dimensions: {len(embeddings[0])}")

    print("Embedding test successful!")


if __name__ == "__main__":
    main()