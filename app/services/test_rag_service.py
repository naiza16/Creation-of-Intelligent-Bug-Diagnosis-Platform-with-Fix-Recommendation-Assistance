from app.services.rag_service import RAGService


rag_service = RAGService(top_k=5)


query = """
Payment API is returning a 500 Internal Server Error.
Users are unable to complete payments during checkout.
NullPointerException occurs because the user object is null
during payment processing.
"""


similar_bugs = rag_service.retrieve_similar_bugs(
    query=query,
)


historical_context = rag_service.build_historical_context(
    similar_bugs=similar_bugs,
)


print("\n===== RETRIEVED HISTORICAL CONTEXT =====\n")
print(historical_context)