from app.agents.duplicate_detection_agent import DuplicateDetectionAgent


agent = DuplicateDetectionAgent(
    distance_threshold=1.05
)


test_cases = [
    {
        "name": "Payment-related bug",
        "bugs": [
            {
                "bug_id": "512070",
                "distance": 1.0374,
                "text": "Problem with payment gateway",
                "metadata": {},
            }
        ],
    },
    {
        "name": "Unrelated profile bug",
        "bugs": [
            {
                "bug_id": "900001",
                "distance": 1.20,
                "text": "Profile image upload failure",
                "metadata": {},
            }
        ],
    },
]


for case in test_cases:

    result = agent.analyze(case["bugs"])

    print("\n" + "=" * 60)
    print(f"TEST CASE: {case['name']}")
    print("=" * 60)

    print(f"Is Duplicate : {result.is_duplicate}")
    print(f"Similar Bug  : {result.similar_bug_id}")
    print(f"Similarity   : {result.similarity}")
    print(f"Confidence   : {result.confidence}")
    print(f"Reasoning    : {result.reasoning}")