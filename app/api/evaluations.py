
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.services.triage_evaluator import run_triage_evaluation
from app.services.log_analysis_evaluator import (
    run_evaluation as run_log_analysis_evaluation,
)
from app.services.duplicate_detection_evaluator import (
    run_evaluation as run_duplicate_detection_evaluation,
)
from app.services.root_cause_evaluator import (
    run_evaluation as run_root_cause_evaluation,
)
from app.services.remediation_evaluator import (
    run_evaluation as run_remediation_evaluation,
)
from app.services.retrieval_evaluator import evaluate_retrieval
from app.services.actual_remediation_evaluator import (
    main as run_actual_remediation_evaluation,
)
from app.services.ollama_remediation_evaluator import (
    run_evaluation as run_ollama_remediation_evaluation,
)


router = APIRouter(
    prefix="/evaluations",
    tags=["Evaluations"],
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
VALIDATION_DIR = PROJECT_ROOT / "data" / "validation"

RESULT_FILES = {
    "triage": "triage_evaluation_results.json",
    "log_analysis": "log_analysis_evaluation_results.json",
    "duplicate_detection": "duplicate_detection_evaluation_results.json",
    "root_cause": "root_cause_evaluation_results.json",
    "remediation": "remediation_evaluation_results.json",
    "retrieval": "retrieval_evaluation_results.json",
    "actual_remediation": "actual_remediation_evaluation_results.json",
    "ollama_remediation": "ollama_remediation_evaluation_results.json",
}


def read_report(evaluation_name: str):
    filename = RESULT_FILES[evaluation_name]
    report_path = VALIDATION_DIR / filename

    if not report_path.exists():
        return None

    try:
        with report_path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not read {filename}: {str(exc)}",
        )


@router.get("/results")
def get_evaluation_results():
    results = {}

    for name in RESULT_FILES:
        report = read_report(name)

        results[name] = {
            "available": report is not None,
            "report": report,
        }

    return {
        "status": "success",
        "evaluations": results,
    }


@router.post("/run/{evaluation_name}")
def run_evaluation(evaluation_name: str):
    if evaluation_name not in RESULT_FILES:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Unknown evaluator: {evaluation_name}. "
                f"Available evaluators: {list(RESULT_FILES.keys())}"
            ),
        )

    try:
        if evaluation_name == "triage":
            report = run_triage_evaluation()

            report_path = (
                VALIDATION_DIR / RESULT_FILES["triage"]
            )
            VALIDATION_DIR.mkdir(
                parents=True,
                exist_ok=True,
            )
            report_path.write_text(
                json.dumps(report, indent=4),
                encoding="utf-8",
            )

        elif evaluation_name == "log_analysis":
            report = run_log_analysis_evaluation()

        elif evaluation_name == "duplicate_detection":
            report = run_duplicate_detection_evaluation()

        elif evaluation_name == "root_cause":
            report = run_root_cause_evaluation()

        elif evaluation_name == "remediation":
            report = run_remediation_evaluation()

        elif evaluation_name == "retrieval":
            evaluate_retrieval()
            report = read_report("retrieval")

        elif evaluation_name == "actual_remediation":
            run_actual_remediation_evaluation()
            report = read_report("actual_remediation")

        elif evaluation_name == "ollama_remediation":
            run_ollama_remediation_evaluation()
            report = read_report("ollama_remediation")

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported evaluator.",
            )

        if report is None:
            raise HTTPException(
                status_code=500,
                detail="Evaluator completed but no report was generated.",
            )

        return {
            "status": "success",
            "evaluation_name": evaluation_name,
            "report": report,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Evaluation failed: {str(exc)}",
        )
