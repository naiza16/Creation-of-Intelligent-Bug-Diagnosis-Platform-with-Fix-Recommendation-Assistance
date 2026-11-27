from app.agents.duplicate_detection_agent import DuplicateDetectionAgent
from app.services.historical_bug_retriever import HistoricalBugRetriever


# --------------------------------------------------
# 1. Create retriever
# --------------------------------------------------

retriever = HistoricalBugRetriever()


# --------------------------------------------------
# 2. Search historical bugs
# --------------------------------------------------

query = """
Payment API is returning a 500 Internal Server Error.
Users are unable to complete payments during checkout.

NullPointerException:
Cannot invoke User.getId() because user is null.

PaymentService.processPayment
PaymentController.createPayment
"""

print("\nSearching historical bugs...")
print("=" * 50)

similar_bugs = retriever.search(
    query=query,
    top_k=5,
)


# --------------------------------------------------
# 3. Display retrieved bugs
# --------------------------------------------------

print("\nHISTORICAL BUGS")
print("=" * 50)

for index, bug in enumerate(similar_bugs, start=1):
    print(f"\n#{index}")
    print(f"Bug ID   : {bug['bug_id']}")
    print(f"Distance : {bug['distance']}")
    print(f"Text     : {bug['text'][:300]}")


# --------------------------------------------------
# 4. Run Duplicate Detection Agent
# --------------------------------------------------

agent = DuplicateDetectionAgent(
    distance_threshold=1.05
)

result = agent.analyze(similar_bugs)


# --------------------------------------------------
# 5. Display duplicate detection result
# --------------------------------------------------

print("\nDUPLICATE DETECTION RESULT")
print("=" * 50)

print(f"Is Duplicate : {result.is_duplicate}")
print(f"Similar Bug  : {result.similar_bug_id}")
print(f"Similarity   : {result.similarity}")
print(f"Confidence   : {result.confidence}")
print(f"Reasoning    : {result.reasoning}")