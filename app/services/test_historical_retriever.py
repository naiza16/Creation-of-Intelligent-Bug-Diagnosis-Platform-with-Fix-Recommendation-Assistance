from app.services.historical_bug_retriever import (
    HistoricalBugRetriever,
)


retriever = HistoricalBugRetriever()


query = """
Payment API is returning a 500 error.
Users cannot complete payments.
NullPointerException occurs because the user object is null
during payment processing.
"""


results = retriever.search(
    query=query,
    top_k=5,
)


print("\n===== SIMILAR HISTORICAL BUGS =====\n")

for index, bug in enumerate(results, start=1):
    print(f"--- Result {index} ---")
    print(f"Bug ID: {bug['bug_id']}")
    print(f"Distance: {bug['distance']}")
    print(f"Metadata: {bug['metadata']}")
    print(f"Bug Text: {bug['text'][:500]}")
    print()