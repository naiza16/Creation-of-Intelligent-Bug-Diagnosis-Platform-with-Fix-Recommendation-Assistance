
import json
import time
from pathlib import Path

from app.agents.remediation_agent import RemediationAgent
from app.schemas.remediation import RemediationResult


RESULT_FILE = Path(
    "data/validation/actual_remediation_evaluation_results.json"
)

TEST_CASES = [
    {
        "id": "REM-001",
        "title": "Database connection timeout",
        "description": (
            "The application fails to execute database queries "
            "because the database connection times out."
        ),
        "log_analysis": {
            "exception_type": "ConnectionError",
            "error_message": "Database connection timed out",
            "failure_point": "Database query execution",
        },
        "root_cause": {
            "root_cause": (
                "Possible database or network connectivity failure."
            ),
            "confidence": 0.85,
        },
        "historical_bugs": [],
        "expected_keywords": [
            "database",
            "connection",
        ],
    },
    {
        "id": "REM-002",
        "title": "Login session NullPointerException",
        "description": (
            "Users cannot log in because the application encounters "
            "a null session reference during authentication."
        ),
        "log_analysis": {
            "exception_type": "NullPointerException",
            "error_message": (
                "Authentication failed due to null session reference"
            ),
            "failure_point": "Login authentication",
        },
        "root_cause": {
            "root_cause": (
                "Possible uninitialized or missing session object."
            ),
            "confidence": 0.85,
        },
        "historical_bugs": [],
        "expected_keywords": [
            "session",
            "null",
        ],
    },
    {
        "id": "REM-003",
        "title": "Invalid API request payload",
        "description": (
            "The API rejects requests because the incoming payload "
            "contains invalid or incorrectly formatted data."
        ),
        "log_analysis": {
            "exception_type": "ValueError",
            "error_message": "Invalid request payload",
            "failure_point": "API request validation",
        },
        "root_cause": {
            "root_cause": (
                "Possible invalid request data or insufficient "
                "payload validation."
            ),
            "confidence": 0.65,
        },
        "historical_bugs": [],
        "expected_keywords": [
            "request",
            "validation",
            "payload",
        ],
    },
]


def evaluate_case(agent, case):
    start_time = time.perf_counter()
    checks = {}

    try:
        result = agent.analyze(
            bug_title=case["title"],
            bug_description=case["description"],
            log_analysis=case["log_analysis"],
            root_cause=case["root_cause"],
            historical_bugs=case["historical_bugs"],
        )

        if isinstance(result, RemediationResult):
            data = result.model_dump()
        else:
            data = RemediationResult.model_validate(
                result
            ).model_dump()

        checks["schema_valid"] = True

        recommended_fix = data["recommended_fix"].lower()

        checks["recommended_fix_non_empty"] = bool(
            data["recommended_fix"].strip()
        )

        checks["technical_relevance"] = all(
            keyword.lower() in recommended_fix
            for keyword in case["expected_keywords"]
        )

        checks["confidence_in_range"] = (
            0.0 <= data["confidence"] <= 1.0
        )

        checks["reasoning_present"] = bool(
            data["reasoning"].strip()
        )

        checks["investigation_steps_present"] = (
            len(data["investigation_steps"]) > 0
        )

        checks["alternative_fixes_valid"] = all(
            isinstance(item, str) and item.strip()
            for item in data["alternative_fixes"]
        )

        checks["supporting_evidence_valid"] = all(
            isinstance(item, str) and item.strip()
            for item in data["supporting_evidence"]
        )

        checks["insufficient_evidence_handling"] = (
            "investigat" in (
                data["recommended_fix"] + " " + data["reasoning"]
            ).lower()
            or bool(data["supporting_evidence"])
        )

        return {
            "case_id": case["id"],
            "status": "SUCCESS",
            "checks": checks,
            "output": data,
            "duration_seconds": round(
                time.perf_counter() - start_time, 2
            ),
        }

    except Exception as exc:
        return {
            "case_id": case["id"],
            "status": "ERROR",
            "checks": checks,
            "error": str(exc),
            "duration_seconds": round(
                time.perf_counter() - start_time, 2
            ),
        }


def main():
    agent = RemediationAgent()

    results = []

    for case in TEST_CASES:
        print(f"\nRunning {case['id']} ...")

        result = evaluate_case(agent, case)
        results.append(result)

        print(f"Status: {result['status']}")

        for check, passed in result["checks"].items():
            print(
                f"  {check}: "
                f"{'PASS' if passed else 'FAIL'}"
            )

        print(
            f"Duration: {result['duration_seconds']} seconds"
        )

    total_checks = sum(
        len(result["checks"]) for result in results
    )

    passed_checks = sum(
        sum(result["checks"].values())
        for result in results
    )

    score = (
        passed_checks / total_checks * 100
        if total_checks else 0
    )

    report = {
        "total_cases": len(results),
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": total_checks - passed_checks,
        "evaluation_score": round(score, 2),
        "results": results,
    }

    RESULT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    RESULT_FILE.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\n========== REMEDIATION QUALITY EVALUATION ==========")
    print(f"Total cases: {len(results)}")
    print(f"Total checks: {total_checks}")
    print(f"Passed: {passed_checks}")
    print(f"Failed: {total_checks - passed_checks}")
    print(f"Evaluation score: {score:.2f}%")
    print(f"Report saved to: {RESULT_FILE}")
    print("====================================================")


if __name__ == "__main__":
    main()
