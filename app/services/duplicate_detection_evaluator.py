
import json
from pathlib import Path

from app.agents.duplicate_detection_agent import DuplicateDetectionAgent


RESULT_FILE = Path(
    "data/validation/duplicate_detection_evaluation_results.json"
)

THRESHOLD = 1.05

TEST_CASES = [
    {
        "id": "DUP-001",
        "description": "Strong duplicate match",
        "similar_bugs": [
            {
                "bug_id": "HIST-101",
                "distance": 0.20,
                "metadata": {
                    "resolution": "Fixed null pointer issue",
                    "severity": "High",
                    "component": "Authentication",
                },
            }
        ],
        "expected": {
            "is_duplicate": True,
            "similar_bug_id": "HIST-101",
            "confidence": round(1 - (0.20 / THRESHOLD) * 0.45, 4),
        },
    },
    {
        "id": "DUP-002",
        "description": "Unrelated bug beyond threshold",
        "similar_bugs": [
            {
                "bug_id": "HIST-102",
                "distance": 1.80,
                "metadata": {
                    "resolution": "Updated UI styling",
                    "severity": "Low",
                    "component": "User Interface",
                },
            }
        ],
        "expected": {
            "is_duplicate": False,
            "similar_bug_id": "HIST-102",
            "confidence": 0.80,
        },
    },
    {
        "id": "DUP-003",
        "description": "No historical matches",
        "similar_bugs": [],
        "expected": {
            "is_duplicate": False,
            "similar_bug_id": None,
            "confidence": 0.95,
        },
    },
    {
        "id": "DUP-004",
        "description": "Multiple matches - closest should be selected",
        "similar_bugs": [
            {
                "bug_id": "HIST-103",
                "distance": 0.70,
                "metadata": {"component": "Database"},
            },
            {
                "bug_id": "HIST-104",
                "distance": 0.15,
                "metadata": {"component": "API"},
            },
            {
                "bug_id": "HIST-105",
                "distance": 1.40,
                "metadata": {"component": "UI"},
            },
        ],
        "expected": {
            "is_duplicate": True,
            "similar_bug_id": "HIST-104",
            "confidence": round(1 - (0.15 / THRESHOLD) * 0.45, 4),
        },
    },
    {
        "id": "DUP-005",
        "description": "Missing historical metadata",
        "similar_bugs": [
            {
                "bug_id": "HIST-106",
                "distance": 0.50,
                "metadata": None,
            }
        ],
        "expected": {
            "is_duplicate": True,
            "similar_bug_id": "HIST-106",
            "confidence": round(1 - (0.50 / THRESHOLD) * 0.45, 4),
        },
    },
    {
        "id": "DUP-006",
        "description": "Exact threshold boundary",
        "similar_bugs": [
            {
                "bug_id": "HIST-107",
                "distance": THRESHOLD,
                "metadata": {},
            }
        ],
        "expected": {
            "is_duplicate": True,
            "similar_bug_id": "HIST-107",
            "confidence": 0.55,
        },
    },
]


def run_evaluation() -> dict:
    agent = DuplicateDetectionAgent(
        distance_threshold=THRESHOLD
    )

    case_results = []
    total_checks = 0
    passed_checks = 0

    for case in TEST_CASES:
        prediction = agent.analyze(
            case["similar_bugs"]
        ).model_dump()

        expected = case["expected"]

        checks = {
            "duplicate_decision": (
                prediction["is_duplicate"]
                == expected["is_duplicate"]
            ),
            "selected_bug_id": (
                prediction["similar_bug_id"]
                == expected["similar_bug_id"]
            ),
            "confidence": (
                prediction["confidence"]
                == expected["confidence"]
            ),
            "similarity_non_negative": (
                prediction["similarity"] >= 0.0
            ),
            "reasoning_non_empty": (
                bool(prediction["reasoning"].strip())
            ),
            "evidence_is_list": (
                isinstance(prediction["evidence"], list)
            ),
            "confidence_in_range": (
                0.0 <= prediction["confidence"] <= 1.0
            ),
        }

        total_checks += len(checks)
        passed_checks += sum(checks.values())

        case_results.append({
            "id": case["id"],
            "description": case["description"],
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

    print("\n========== DUPLICATE DETECTION EVALUATION ==========")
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
            f"  Predicted duplicate: "
            f"{case['predicted']['is_duplicate']}"
        )
        print(
            f"  Selected bug ID: "
            f"{case['predicted']['similar_bug_id']}"
        )
        print(
            f"  Confidence: "
            f"{case['predicted']['confidence']}"
        )

    print(f"\nReport saved to: {RESULT_FILE}")


if __name__ == "__main__":
    main()
