
import json
from pathlib import Path

from app.agents.root_cause_agent import RootCauseAgent


RESULT_FILE = Path(
    "data/validation/root_cause_evaluation_results.json"
)


TEST_CASES = [
    {
        "id": "RCA-001",
        "title": "Application crashes during login",
        "description": "Login fails because an object reference is missing.",
        "log_analysis": {
            "exception_type": "NullPointerException",
            "error_message": "User session is null",
            "failure_point": "AuthService.java:55",
        },
        "historical_bugs": [
            {
                "bug_id": "HIST-101",
                "distance": 0.25,
                "text": "NullPointerException caused by an uninitialized user session.",
                "metadata": {
                    "component": "Authentication",
                    "resolution": "Fixed initialization of user session.",
                },
            }
        ],
        "expected": {
            "confidence": 0.85,
            "evidence_count": 8,
            "expected_exception": "NullPointerException",
        },
    },
    {
        "id": "RCA-002",
        "title": "Database connection failure",
        "description": "Application cannot connect to the database.",
        "log_analysis": {
            "exception_type": "ConnectionError",
            "error_message": "Database connection refused",
            "failure_point": "database.py:42",
        },
        "historical_bugs": [
            {
                "bug_id": "HIST-102",
                "distance": 0.35,
                "text": "Database connection refused because the service was unavailable.",
                "metadata": {
                    "component": "Database",
                    "resolution": "Restored database connectivity.",
                },
            }
        ],
        "expected": {
            "confidence": 0.85,
            "evidence_count": 8,
            "expected_exception": "ConnectionError",
        },
    },
    {
        "id": "RCA-003",
        "title": "Invalid API request",
        "description": "API rejects a malformed request.",
        "log_analysis": {
            "exception_type": "ValueError",
            "error_message": "Invalid request payload",
            "failure_point": "api.py:25",
        },
        "historical_bugs": [
            {
                "bug_id": "HIST-103",
                "distance": 0.45,
                "text": "API validation failed because required request fields were missing.",
                "metadata": {
                    "component": "API",
                    "resolution": "Added request payload validation.",
                },
            }
        ],
        "expected": {
            "confidence": 0.65,
            "evidence_count": 8,
            "expected_exception": "ValueError",
        },
    },
    {
        "id": "RCA-004",
        "title": "Application failure without logs",
        "description": "Application is not behaving as expected.",
        "log_analysis": None,
        "historical_bugs": [
            {
                "bug_id": "HIST-104",
                "distance": 0.50,
                "text": "Historical application failure.",
                "metadata": {
                    "component": "General",
                    "resolution": "Applied an application fix.",
                },
            }
        ],
        "expected": {
            "confidence": 0.50,
            "evidence_count": 5,
            "expected_exception": None,
        },
    },
    {
        "id": "RCA-005",
        "title": "Unknown application error",
        "description": "No useful historical defect was retrieved.",
        "log_analysis": None,
        "historical_bugs": [],
        "expected": {
            "confidence": 0.30,
            "evidence_count": 0,
            "expected_exception": None,
        },
    },
    {
        "id": "RCA-006",
        "title": "Unrelated historical defect",
        "description": "A payment service is failing.",
        "log_analysis": {
            "exception_type": "ValueError",
            "error_message": "Payment amount is invalid",
            "failure_point": None,
        },
        "historical_bugs": [
            {
                "bug_id": "HIST-106",
                "distance": 1.90,
                "text": "Unrelated UI button alignment problem.",
                "metadata": {
                    "component": "User Interface",
                    "resolution": "Adjusted button styling.",
                },
            }
        ],
        "expected": {
            "confidence": 0.65,
            "evidence_count": 7,
            "expected_exception": "ValueError",
        },
    },
]


def run_evaluation() -> dict:
    agent = RootCauseAgent()

    results = []
    total_checks = 0
    passed_checks = 0

    for case in TEST_CASES:
        prediction = agent.analyze(
            bug_title=case["title"],
            bug_description=case["description"],
            log_analysis=case["log_analysis"],
            historical_bugs=case["historical_bugs"],
        ).model_dump()

        expected = case["expected"]

        checks = {
            "root_cause_non_empty": bool(prediction["root_cause"].strip()),
            "confidence": (
                prediction["confidence"] == expected["confidence"]
            ),
            "evidence_count": (
                len(prediction["supporting_evidence"])
                == expected["evidence_count"]
            ),
            "reasoning_non_empty": bool(prediction["reasoning"].strip()),
            "confidence_in_range": (
                0.0 <= prediction["confidence"] <= 1.0
            ),
        }

        if expected["expected_exception"]:
            checks["exception_in_evidence"] = any(
                expected["expected_exception"] in item
                for item in prediction["supporting_evidence"]
            )

        total_checks += len(checks)
        passed_checks += sum(checks.values())

        results.append({
            "id": case["id"],
            "checks": checks,
            "predicted": prediction,
        })

    report = {
        "total_cases": len(TEST_CASES),
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": total_checks - passed_checks,
        "accuracy": (
            passed_checks / total_checks * 100
            if total_checks else 0
        ),
        "case_results": results,
    }

    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with RESULT_FILE.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return report


def main():
    report = run_evaluation()

    print("\n========== RCA EVALUATION ==========")
    print(f"Total cases: {report['total_cases']}")
    print(f"Total checks: {report['total_checks']}")
    print(f"Passed checks: {report['passed_checks']}")
    print(f"Failed checks: {report['failed_checks']}")
    print(f"Evaluation score: {report['accuracy']:.2f}%")

    for case in report["case_results"]:
        print(f"\n{case['id']}")

        for check, passed in case["checks"].items():
            print(f"  {check}: {'PASS' if passed else 'FAIL'}")

        print(
            f"  Predicted confidence: "
            f"{case['predicted']['confidence']}"
        )

        print(
            f"  Root cause: "
            f"{case['predicted']['root_cause']}"
        )

    print(f"\nReport saved to: {RESULT_FILE}")


if __name__ == "__main__":
    main()
