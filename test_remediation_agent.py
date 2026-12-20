
from app.agents.remediation_agent import RemediationAgent


def test_remediation_agent():

    agent = RemediationAgent()

    # Sample bug report
    bug_title = "Payment API returning 500 error"

    bug_description = (
        "Users are unable to complete payments during checkout "
        "because the payment API fails while processing requests."
    )

    # Log Analysis result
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
        "confidence": 0.95,
    }

    # Root Cause result
    root_cause = {
        "root_cause": (
            "A null object reference is being accessed during "
            "payment processing."
        ),
        "confidence": 0.85,
        "supporting_evidence": [
            "Detected NullPointerException",
            "User object is null",
            "Failure point: PaymentService.processPayment",
        ],
        "reasoning": (
            "The application attempts to access a User object "
            "that has not been initialized."
        ),
    }

    # Historical bug results
    historical_bugs = [
        {
            "bug_id": "512070",
            "text": (
                "Payment gateway failed while processing online payments."
            ),
            "distance": 1.02,
            "metadata": {
                "component": "Payment",
                "severity": "normal",
                "resolution": "FIXED",
            },
        },
        {
            "bug_id": "512071",
            "text": (
                "Payment transaction failed due to missing user information."
            ),
            "distance": 1.15,
            "metadata": {
                "component": "Payment",
                "severity": "major",
                "resolution": "FIXED",
            },
        },
    ]

    print("\n" + "=" * 60)
    print("REMEDIATION AGENT TEST")
    print("=" * 60)

    try:
        result = agent.analyze(
            bug_title=bug_title,
            bug_description=bug_description,
            log_analysis=log_analysis,
            root_cause=root_cause,
            historical_bugs=historical_bugs,
        )

        print("\nRecommended Fix:")
        print(result.recommended_fix)

        print("\nAlternative Fixes:")
        for fix in result.alternative_fixes:
            print("-", fix)

        print("\nInvestigation Steps:")
        for step in result.investigation_steps:
            print("-", step)

        print("\nConfidence:")
        print(result.confidence)

        print("\nSupporting Evidence:")
        for evidence in result.supporting_evidence:
            print("-", evidence)

        print("\nReasoning:")
        print(result.reasoning)

        print("\n" + "=" * 60)
        print("REMEDIATION AGENT TEST PASSED")
        print("=" * 60)

    except Exception as exc:
        print("\nREMEDIATION AGENT TEST FAILED")
        print("Error:", str(exc))
        raise


if __name__ == "__main__":
    test_remediation_agent()
