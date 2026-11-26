import json
from pathlib import Path

from app.orchestration.bug_orchestrator import BugOrchestrator
from app.schemas.bugs import BugSubmission


VALIDATION_FILE = Path("data/validation/validation_cases.json")


def load_validation_cases() -> list[dict]:
    with VALIDATION_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def calculate_accuracy(
    expected: list[str],
    predicted: list[str],
) -> float:
    if not expected:
        return 0.0

    correct = sum(
        1
        for expected_value, predicted_value in zip(
            expected,
            predicted,
        )
        if expected_value == predicted_value
    )

    return (correct / len(expected)) * 100


def run_validation() -> dict:
    cases = load_validation_cases()
    orchestrator = BugOrchestrator()

    severity_expected = []
    severity_predicted = []

    priority_expected = []
    priority_predicted = []

    component_expected = []
    component_predicted = []

    case_results = []

    for case in cases:
        bug = BugSubmission(
            title=case["title"],
            description=case["description"],
            stack_trace=case.get("stack_trace"),
            logs=case.get("logs"),
            environment=case.get("environment"),
        )

        result = orchestrator.analyze_bug(bug)

        triage = result["triage"]

        expected = case["expected"]

        predicted_severity = (
            triage["severity"] if triage else None
        )

        predicted_priority = (
            triage["priority"] if triage else None
        )

        predicted_component = (
            triage["component"] if triage else None
        )

        severity_expected.append(expected["severity"])
        severity_predicted.append(predicted_severity)

        priority_expected.append(expected["priority"])
        priority_predicted.append(predicted_priority)

        component_expected.append(expected["component"])
        component_predicted.append(predicted_component)

        case_results.append(
            {
                "id": case["id"],
                "severity_correct": (
                    expected["severity"] == predicted_severity
                ),
                "priority_correct": (
                    expected["priority"] == predicted_priority
                ),
                "component_correct": (
                    expected["component"] == predicted_component
                ),
                "predicted": {
                    "severity": predicted_severity,
                    "priority": predicted_priority,
                    "component": predicted_component,
                },
                "expected": {
                    "severity": expected["severity"],
                    "priority": expected["priority"],
                    "component": expected["component"],
                },
            }
        )

    return {
        "total_cases": len(cases),
        "severity_accuracy": calculate_accuracy(
            severity_expected,
            severity_predicted,
        ),
        "priority_accuracy": calculate_accuracy(
            priority_expected,
            priority_predicted,
        ),
        "component_accuracy": calculate_accuracy(
            component_expected,
            component_predicted,
        ),
        "case_results": case_results,
    }


def main() -> None:
    print("=" * 60)
    print("M2.4 ACCURACY VALIDATION")
    print("=" * 60)

    results = run_validation()

    print(f"Total validation cases: {results['total_cases']}")

    print(
        f"Severity accuracy: "
        f"{results['severity_accuracy']:.2f}%"
    )

    print(
        f"Priority accuracy: "
        f"{results['priority_accuracy']:.2f}%"
    )

    print(
        f"Component accuracy: "
        f"{results['component_accuracy']:.2f}%"
    )

    print("\nCase Results:")

    for case in results["case_results"]:
        severity_status = (
            "PASS"
            if case["severity_correct"]
            else "FAIL"
        )

        priority_status = (
            "PASS"
            if case["priority_correct"]
            else "FAIL"
        )

        component_status = (
            "PASS"
            if case["component_correct"]
            else "FAIL"
        )

        print(
            f"{case['id']} | "
            f"Severity: {severity_status} | "
            f"Priority: {priority_status} | "
            f"Component: {component_status}"
        )

        if not (
            case["severity_correct"]
            and case["priority_correct"]
            and case["component_correct"]
        ):
            print(
                f"    Expected: "
                f"Severity={case['expected']['severity']}, "
                f"Priority={case['expected']['priority']}, "
                f"Component={case['expected']['component']}"
            )

            print(
                f"    Predicted: "
                f"Severity={case['predicted']['severity']}, "
                f"Priority={case['predicted']['priority']}, "
                f"Component={case['predicted']['component']}"
            )


if __name__ == "__main__":
    main()