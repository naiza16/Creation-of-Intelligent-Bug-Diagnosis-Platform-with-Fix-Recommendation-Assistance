from fastapi import APIRouter, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.bug import Bug
from app.schemas.bugs import BugSubmission
from app.api.bugs import bug_orchestrator, get_bug_language

router = APIRouter(prefix="/bugs", tags=["Bugs - asynchronous"])


def _run_analysis(bug_id: int, submission: BugSubmission) -> None:
    """Run the expensive diagnosis after the HTTP response has been returned."""
    db: Session = SessionLocal()
    try:
        result = bug_orchestrator.analyze_bug(submission)
        record = db.query(Bug).filter(Bug.id == bug_id).first()
        if record is None:
            return

        triage = result.get("triage") or {}
        record.severity = triage.get("severity")
        record.priority = triage.get("priority")
        record.component = triage.get("component")
        record.detected_language = get_bug_language(submission)
        result["analysis_status"] = "completed"
        record.analysis_result = result
        db.commit()
    except Exception as exc:
        db.rollback()
        record = db.query(Bug).filter(Bug.id == bug_id).first()
        if record is not None:
            record.analysis_result = {
                "analysis_status": "failed",
                "analysis_error": str(exc),
                "errors": [{"stage": "orchestration", "error": str(exc)}],
            }
            db.commit()
    finally:
        db.close()


@router.post("/async", status_code=202)
def submit_bug_async(
    submission: BugSubmission,
    background_tasks: BackgroundTasks,
):
    """Persist a report immediately and start diagnosis in the background."""
    db: Session = SessionLocal()
    try:
        record = Bug(
            title=submission.title.strip(),
            description=submission.description.strip(),
            stack_trace=submission.stack_trace,
            logs=submission.logs,
            environment=submission.environment,
            analysis_result={"analysis_status": "processing"},
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        bug_id = record.id
    except Exception:
        db.rollback()
        raise HTTPException(status_code=503, detail="Could not save the bug report.")
    finally:
        db.close()

    background_tasks.add_task(_run_analysis, bug_id, submission)
    return {
        "status": "accepted",
        "bug_id": bug_id,
        "id": bug_id,
        "title": submission.title,
        "analysis_status": "processing",
        "message": "Bug report saved. Diagnosis is running in the background.",
    }


@router.get("/{bug_id}/status")
def get_bug_analysis_status(bug_id: int):
    db: Session = SessionLocal()
    try:
        record = db.query(Bug).filter(Bug.id == bug_id).first()
        if record is None:
            raise HTTPException(status_code=404, detail="Bug report not found.")
        result = record.analysis_result or {}
        return {
            "bug_id": record.id,
            "analysis_status": result.get("analysis_status", "completed"),
            "current_stage": result.get("current_stage"),
            "analysis_error": result.get("analysis_error"),
            "analysis_result": result,
        }
    finally:
        db.close()


@router.get("/{bug_id}")
def get_bug_detail(bug_id: int):
    db: Session = SessionLocal()
    try:
        record = db.query(Bug).filter(Bug.id == bug_id).first()
        if record is None:
            raise HTTPException(status_code=404, detail="Bug report not found.")
        return {
            "id": record.id,
            "bug_id": record.id,
            "title": record.title,
            "description": record.description,
            "stack_trace": record.stack_trace,
            "logs": record.logs,
            "environment": record.environment,
            "severity": record.severity,
            "priority": record.priority,
            "component": record.component,
            "detected_language": record.detected_language,
            "created_at": record.created_at.isoformat(),
            "analysis_result": record.analysis_result or {},
            **(record.analysis_result or {}),
        }
    finally:
        db.close()


@router.get("/history/summary")
def get_bug_history_summary(
    limit: int = 20,
    offset: int = 0,
):
    """Return lightweight rows for dashboard/history; omit large analysis JSON."""
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    db: Session = SessionLocal()
    try:
        query = db.query(Bug).order_by(Bug.created_at.desc())
        total = query.count()
        records = query.offset(offset).limit(limit).all()
        items = []
        for record in records:
            result = record.analysis_result or {}
            items.append({
                "id": record.id,
                "title": record.title,
                "description": record.description,
                "severity": record.severity,
                "priority": record.priority,
                "component": record.component,
                "environment": record.environment,
                "detected_language": record.detected_language,
                "created_at": record.created_at.isoformat(),
                "analysis_status": result.get("analysis_status", "completed"),
                "has_analysis": bool(result.get("triage") or result.get("root_cause") or result.get("remediation")),
                "knowledge_base_status": (result.get("resolution_tracking") or {}).get("knowledge_base_status", "NOT_ADDED"),
            })
        return {
            "status": "success",
            "total": total,
            "limit": limit,
            "offset": offset,
            "bugs": items,
        }
    finally:
        db.close()
