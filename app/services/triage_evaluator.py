
import json
from pathlib import Path

from app.agents.triage_agent import TriageAgent
from app.schemas.bugs import BugSubmission


VALIDATION_FILE = Path("data/validation/validation_cases.json")
RESULTS_FILE = Path("data/validation/triage_evaluation_results.json")


def run_triage_evaluation() -> dict:
    with VALIDATION_FILE.open("r", encoding="utf-8") as file:
        cases = json.load(file)

    agent = TriageAgent()
    results = []

    severity_correct = 0
    priority_correct = 0
    component_correct = 0

    for case in cases:
        bug = BugSubmission(
            title=case["title"],
            description=case["description"],
            stack_trace=case.get("stack_trace"),
            logs=case.get("logs"),
            environment=case.get("environment"),
        )

        prediction = agent.analyze(bug)
        expected = case["expected"]

        severity_match = prediction.severity == expected["severity"]
        priority_match = prediction.priority == expected["priority"]
        component_match = prediction.component == expected["component"]

        severity_correct += severity_match
        priority_correct += priority_match
        component_correct += component_match

        results.append({
            "id": case["id"],
            "title": case["title"],
            "expected": expected,
            "predicted": {
                "severity": prediction.severity,
                "priority": prediction.priority,
                "component": prediction.component,
            },
            "confidence": prediction.confidence,
            "severity_correct": severity_match,
            "priority_correct": priority_match,
            "component_correct": component_match,
        })

    total = len(cases)

    report = {
        "total_cases": total,
        "severity_accuracy": (
            severity_correct / total * 100 if total else 0
        ),
        "priority_accuracy": (
            priority_correct / total * 100 if total else 0
        ),
        "component_accuracy": (
            component_correct / total * 100 if total else 0
        ),
        "case_results": results,
    }

    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    with RESULTS_FILE.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    return report


def main():
    results = run_triage_evaluation()

    print("\n========== TRIAGE EVALUATION ==========")
    print(f"Total cases: {results['total_cases']}")
    print(f"Severity accuracy: {results['severity_accuracy']:.2f}%")
    print(f"Priority accuracy: {results['priority_accuracy']:.2f}%")
    print(f"Component accuracy: {results['component_accuracy']:.2f}%")

    print("\n========== CASE-WISE RESULTS ==========")

    for case in results["case_results"]:
        print(f"\n{case['id']} - {case['title']}")
        print(f"Expected: {case['expected']}")
        print(f"Predicted: {case['predicted']}")
        print(f"Confidence: {case['confidence']}")
        print(
            f"Severity: {'PASS' if case['severity_correct'] else 'FAIL'}"
        )
        print(
            f"Priority: {'PASS' if case['priority_correct'] else 'FAIL'}"
        )
        print(
            f"Component: {'PASS' if case['component_correct'] else 'FAIL'}"
        )

    print(f"\nReport saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
