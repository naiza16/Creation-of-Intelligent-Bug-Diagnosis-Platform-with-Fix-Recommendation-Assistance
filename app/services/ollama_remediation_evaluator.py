
import json
import time
from pathlib import Path

from app.ai.ollama_client import OllamaClient
from app.schemas.bugs import BugSubmission
from app.schemas.remediation import RemediationResult
from app.orchestration.bug_orchestrator import BugOrchestrator


RESULT_FILE = Path(
    "data/validation/ollama_remediation_evaluation_results.json"
)


TEST_CASES = [
    {
        "id": "OLLAMA-001",
        "title": "Database connection timeout",
        "description": (
            "The application fails to connect to the database "
            "and returns a connection timeout error."
        ),
        "stack_trace": (
            "ConnectionError: database connection timed out"
        ),
        "logs": "Database connection timeout while executing query.",
        "environment": "Production",
    },
    {
        "id": "OLLAMA-002",
        "title": "NullPointerException during login",
        "description": (
            "The login operation crashes when accessing the "
            "user session object."
        ),
        "stack_trace": (
            "NullPointerException: user session is null"
        ),
        "logs": "Authentication failed due to null session reference.",
        "environment": "Java application",
    },
    {
        "id": "OLLAMA-003",
        "title": "Invalid API request payload",
        "description": (
            "The API rejects requests containing missing or "
            "incorrectly formatted required fields."
        ),
        "stack_trace": "ValueError: Invalid request payload",
        "logs": "Request validation failed.",
        "environment": "Development",
    },
]


def validate_remediation(data):
    checks = {}

    try:
        remediation = RemediationResult.model_validate(data)

        checks["schema_valid"] = True
        checks["recommended_fix_non_empty"] = bool(
            remediation.recommended_fix.strip()
        )
        checks["confidence_in_range"] = (
            0 <= remediation.confidence <= 1
        )
        checks["reasoning_non_empty"] = bool(
            remediation.reasoning.strip()
        )
        checks["investigation_steps_present"] = (
            len(remediation.investigation_steps) > 0
        )
        checks["alternative_fixes_valid"] = isinstance(
            remediation.alternative_fixes, list
        )
        checks["supporting_evidence_valid"] = isinstance(
            remediation.supporting_evidence, list
        )

        return checks, remediation.model_dump()

    except Exception as exc:
        checks["schema_valid"] = False

        return checks, {
            "validation_error": str(exc)
        }


def run_evaluation():
    orchestrator = BugOrchestrator()

    results = []

    for case in TEST_CASES:
        print(f"\nRunning {case['id']} ...")

        bug = BugSubmission(
            title=case["title"],
            description=case["description"],
            stack_trace=case["stack_trace"],
            logs=case["logs"],
            environment=case["environment"],
        )

        start = time.perf_counter()

        try:
            output = orchestrator.analyze_bug(bug)

            duration = round(
                time.perf_counter() - start, 2
            )

            remediation = output.get("remediation")
            diagnosis = output.get("ai_diagnosis")

            if remediation:
                checks, validated_remediation = (
                    validate_remediation(remediation)
                )
            else:
                checks = {
                    "remediation_generated": False
                }
                validated_remediation = None

            checks["ai_diagnosis_generated"] = bool(
                diagnosis
                and diagnosis.get("response", "").strip()
            )

            checks["no_orchestration_errors"] = (
                len(output.get("errors", [])) == 0
            )

            results.append({
                "id": case["id"],
                "duration_seconds": duration,
                "checks": checks,
                "remediation": validated_remediation,
                "ai_diagnosis": diagnosis,
                "errors": output.get("errors", []),
            })

        except Exception as exc:
            results.append({
                "id": case["id"],
                "checks": {
                    "execution_successful": False
                },
                "error": str(exc),
            })

    total_checks = sum(
        len(item["checks"]) for item in results
    )

    passed_checks = sum(
        sum(item["checks"].values())
        for item in results
    )

    report = {
        "model": "gemma3:4b",
        "total_cases": len(TEST_CASES),
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "failed_checks": total_checks - passed_checks,
        "evaluation_score": (
            round(passed_checks / total_checks * 100, 2)
            if total_checks else 0
        ),
        "case_results": results,
    }

    RESULT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    RESULT_FILE.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n========== OLLAMA REMEDIATION EVALUATION ==========")
    print("Model: gemma3:4b")
    print("Total cases:", report["total_cases"])
    print("Total checks:", total_checks)
    print("Passed checks:", passed_checks)
    print("Failed checks:", total_checks - passed_checks)
    print("Evaluation score:", f"{report['evaluation_score']}%")

    for item in results:
        print(f"\n{item['id']}")

        for name, passed in item["checks"].items():
            print(
                f"  {name}: "
                f"{'PASS' if passed else 'FAIL'}"
            )

        if "duration_seconds" in item:
            print(
                "  Duration:",
                item["duration_seconds"],
                "seconds"
            )

        if item.get("errors"):
            print("  Errors:", item["errors"])

    print("\nReport saved to:", RESULT_FILE)


if __name__ == "__main__":
    run_evaluation()
