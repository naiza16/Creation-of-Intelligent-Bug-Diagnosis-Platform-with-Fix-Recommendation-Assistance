from app.agents.root_cause_agent import RootCauseAgent


def main():
    agent = RootCauseAgent()

    historical_bugs = [
        {
            "bug_id": "512070",
            "text": "Payment gateway failed while processing online payments.",
            "distance": 1.02,
            "metadata": {
                "component": "Payment",
                "resolution": "FIXED",
            },
        },
        {
            "bug_id": "293374",
            "text": "Users were unable to complete payment on the banking website.",
            "distance": 1.09,
            "metadata": {
                "component": "Payment",
                "resolution": "FIXED",
            },
        },
    ]

    log_analysis = {
        "exception_type": "NullPointerException",
        "error_message": (
            'Cannot invoke "User.getId()" because "user" is null'
        ),
        "failure_point": "PaymentService.processPayment",
        "file_name": "PaymentService.java",
        "class_name": "PaymentService",
        "method_name": "processPayment",
        "line_number": 128,
    }

    result = agent.analyze(
        bug_title="Payment API returning 500 error",
        bug_description=(
            "Users are unable to complete payments during checkout."
        ),
        log_analysis=log_analysis,
        historical_bugs=historical_bugs,
    )

    print("=" * 60)
    print("ROOT CAUSE AGENT TEST")
    print("=" * 60)

    print(f"Root Cause      : {result.root_cause}")
    print(f"Confidence      : {result.confidence}")
    print(f"Reasoning       : {result.reasoning}")

    print("\nSupporting Evidence:")
    for evidence in result.supporting_evidence:
        print(f"- {evidence}")


if __name__ == "__main__":
    main()