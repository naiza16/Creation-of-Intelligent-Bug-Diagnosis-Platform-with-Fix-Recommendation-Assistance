
import json
from pathlib import Path

from app.agents.log_analysis_agent import LogAnalysisAgent
from app.schemas.bugs import BugSubmission


RESULT_FILE = Path(
    "data/validation/log_analysis_evaluation_results.json"
)


TEST_CASES = [
    {
        "id": "LOG-001",
        "description": "Database request failed",
        "stack_trace": (
            'Traceback (most recent call last):\n'
            '  File "database.py", line 42, in connect\n'
            '  File "service.py", line 18, in execute\n'
            'ConnectionError: Database connection failed'
        ),
        "logs": None,
        "expected": {
            "exception_type": "ConnectionError",
            "error_message": "Database connection failed",
            "failure_point": "database.py:42",
            "file_name": "database.py",
            "method_name": "connect",
            "line_number": 42,
            "code_path": "connect -> execute",
        },
    },
    {
        "id": "LOG-002",
        "description": "Authentication service failure",
        "stack_trace": (
            "java.lang.NullPointerException: User session is null\n"
            "\tat com.example.AuthService.login(AuthService.java:55)\n"
            "\tat com.example.AuthController.authenticate(AuthController.java:28)"
        ),
        "logs": None,
        "expected": {
            "exception_type": "NullPointerException",
            "error_message": "User session is null",
            "failure_point": "AuthService.java:55",
            "file_name": "AuthService.java",
            "class_name": "AuthService",
            "method_name": "login",
            "line_number": 55,
            "code_path": "login -> authenticate",
        },
    },
    {
        "id": "LOG-003",
        "description": "Payment service error",
        "stack_trace": None,
        "logs": "ERROR: Payment processing failed",
        "expected": {
            "exception_type": None,
            "error_message": "Payment processing failed",
            "failure_point": None,
            "file_name": None,
            "method_name": None,
            "line_number": None,
            "code_path": None,
        },
    },
    {
        "id": "LOG-004",
        "description": "Application error",
        "stack_trace": None,
        "logs": None,
        "expected": {
            "exception_type": None,
            "error_message": None,
            "failure_point": None,
            "file_name": None,
            "method_name": None,
            "line_number": None,
            "code_path": None,
        },
    },
    {
        "id": "LOG-005",
        "description": "API request failed",
        "stack_trace": (
            'Traceback (most recent call last):\n'
            '  File "api.py", line 25, in process_request\n'
            'ValueError: Invalid request'
        ),
        "logs": None,
        "expected": {
            "exception_type": "ValueError",
            "error_message": "Invalid request",
            "failure_point": "api.py:25",
            "file_name": "api.py",
            "method_name": "process_request",
            "line_number": 25,
            "code_path": "process_request",
        },
    },
]


def run_evaluation() -> dict:
    agent = LogAnalysisAgent()

    results = []
    total_checks = 0
    passed_checks = 0

    for case in TEST_CASES:
        bug = BugSubmission(
            title=case["id"],
            description=case["description"],
            stack_trace=case["stack_trace"],
            logs=case["logs"],
        )

        prediction = agent.analyze(bug).model_dump()

        field_results = {}

        for field, expected_value in case["expected"].items():
            actual_value = prediction[field]

            passed = actual_value == expected_value

            total_checks += 1
            passed_checks += int(passed)

            field_results[field] = {
                "expected": expected_value,
                "predicted": actual_value,
                "passed": passed,
            }

        results.append({
            "id": case["id"],
            "fields": field_results,
            "confidence": prediction["confidence"],
            "reasoning": prediction["reasoning"],
        })

    report = {
        "total_cases": len(TEST_CASES),
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": total_checks - passed_checks,
        "field_accuracy": (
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

    print("\n========== LOG ANALYSIS EVALUATION ==========")
    print(f"Total cases: {report['total_cases']}")
    print(f"Total checks: {report['total_checks']}")
    print(f"Passed checks: {report['passed_checks']}")
    print(f"Failed checks: {report['failed_checks']}")
    print(f"Field accuracy: {report['field_accuracy']:.2f}%")

    for case in report["case_results"]:
        print(f"\n{case['id']}")

        for field, result in case["fields"].items():
            status = "PASS" if result["passed"] else "FAIL"

            print(
                f"  {field}: {status} "
                f"(expected={result['expected']}, "
                f"predicted={result['predicted']})"
            )

    print(f"\nReport saved to: {RESULT_FILE}")


if __name__ == "__main__":
    main()
