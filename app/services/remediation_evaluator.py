
import json
from pathlib import Path

from pydantic import ValidationError

from app.schemas.remediation import RemediationResult


RESULT_FILE = Path(
    "data/validation/remediation_evaluation_results.json"
)


TEST_CASES = [
    {
        "id": "REM-001",
        "description": "Database connection failure",
        "result": {
            "recommended_fix": "Verify database connection settings and restore the database service.",
            "alternative_fixes": [
                "Configure connection pooling.",
                "Add retry handling for temporary connection failures.",
            ],
            "investigation_steps": [
                "Check database service availability.",
                "Verify connection credentials.",
                "Inspect database connection logs.",
            ],
            "confidence": 0.90,
            "supporting_evidence": [
                "Historical database connection failures were resolved by correcting connectivity settings."
            ],
            "reasoning": "The connection error indicates that the application cannot establish the required database connection.",
        },
        "expected_valid": True,
    },
    {
        "id": "REM-002",
        "description": "NullPointerException during login",
        "result": {
            "recommended_fix": "Initialize the user session object before accessing its properties.",
            "alternative_fixes": [
                "Add null checks before accessing session properties."
            ],
            "investigation_steps": [
                "Inspect the login service.",
                "Trace the session initialization flow.",
                "Test login with valid and invalid sessions.",
            ],
            "confidence": 0.85,
            "supporting_evidence": [
                "Historical authentication defects involved uninitialized session objects."
            ],
            "reasoning": "The NullPointerException suggests that an expected object reference is null during execution.",
        },
        "expected_valid": True,
    },
    {
        "id": "REM-003",
        "description": "API request validation failure",
        "result": {
            "recommended_fix": "Validate required request fields before processing the API request.",
            "alternative_fixes": [
                "Add request schema validation."
            ],
            "investigation_steps": [
                "Inspect the incoming request payload.",
                "Check required API fields.",
            ],
            "confidence": 0.75,
            "supporting_evidence": [],
            "reasoning": "The error indicates that the request payload does not satisfy the expected validation rules.",
        },
        "expected_valid": True,
    },
    {
        "id": "REM-004",
        "description": "Missing recommended fix",
        "result": {
            "recommended_fix": "",
            "alternative_fixes": [],
            "investigation_steps": [],
            "confidence": 0.70,
            "supporting_evidence": [],
            "reasoning": "The recommended fix is missing.",
        },
        "expected_valid": False,
    },
    {
        "id": "REM-005",
        "description": "Invalid confidence score",
        "result": {
            "recommended_fix": "Restart the affected backend service.",
            "alternative_fixes": [],
            "investigation_steps": ["Inspect service logs."],
            "confidence": 1.50,
            "supporting_evidence": [],
            "reasoning": "Restarting may restore service availability.",
        },
        "expected_valid": False,
    },
    {
        "id": "REM-006",
        "description": "Missing reasoning",
        "result": {
            "recommended_fix": "Correct the database configuration.",
            "alternative_fixes": [],
            "investigation_steps": ["Verify database configuration."],
            "confidence": 0.80,
            "supporting_evidence": [],
            "reasoning": "",
        },
        "expected_valid": False,
    },
]


def run_evaluation() -> dict:
    case_results = []
    total_checks = 0
    passed_checks = 0

    for case in TEST_CASES:
        try:
            prediction = RemediationResult.model_validate(
                case["result"]
            )
            is_valid = True
            validation_error = None

            checks = {
                "schema_validation": True,
                "recommended_fix_non_empty": bool(
                    prediction.recommended_fix.strip()
                ),
                "confidence_in_range": (
                    0.0 <= prediction.confidence <= 1.0
                ),
                "reasoning_non_empty": bool(
                    prediction.reasoning.strip()
                ),
                "alternative_fixes_are_list": isinstance(
                    prediction.alternative_fixes, list
                ),
                "investigation_steps_are_list": isinstance(
                    prediction.investigation_steps, list
                ),
                "supporting_evidence_is_list": isinstance(
                    prediction.supporting_evidence, list
                ),
            }

        except ValidationError as error:
            is_valid = False
            prediction = None
            validation_error = str(error)

            checks = {
                "schema_validation": False,
            }

        checks["expected_validation_result"] = (
            is_valid == case["expected_valid"]
        )

        total_checks += len(checks)
        passed_checks += sum(checks.values())

        case_results.append({
            "id": case["id"],
            "description": case["description"],
            "expected_valid": case["expected_valid"],
            "actual_valid": is_valid,
            "checks": checks,
            "predicted": (
                prediction.model_dump()
                if prediction else None
            ),
            "validation_error": validation_error,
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
        "case_results": case_results,
    }

    RESULT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with RESULT_FILE.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return report


def main():
    report = run_evaluation()

    print("\n========== REMEDIATION EVALUATION ==========")
    print(f"Total cases: {report['total_cases']}")
    print(f"Total checks: {report['total_checks']}")
    print(f"Passed checks: {report['passed_checks']}")
    print(f"Failed checks: {report['failed_checks']}")
    print(f"Evaluation score: {report['accuracy']:.2f}%")

    for case in report["case_results"]:
        print(f"\n{case['id']} - {case['description']}")

        for check, passed in case["checks"].items():
            print(
                f"  {check}: "
                f"{'PASS' if passed else 'FAIL'}"
            )

        print(
            f"  Expected valid: {case['expected_valid']}"
        )
        print(
            f"  Actual valid: {case['actual_valid']}"
        )

    print(f"\nReport saved to: {RESULT_FILE}")


if __name__ == "__main__":
    main()
