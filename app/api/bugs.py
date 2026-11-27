from fastapi import APIRouter, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.bug import Bug
from app.orchestration.bug_orchestrator import BugOrchestrator
from app.schemas.bugs import BugSubmission
from app.services.bug_processor import (
    process_bug,
    process_uploaded_bug,
)


router = APIRouter(
    prefix="/bugs",
    tags=["Bugs"],
)

bug_orchestrator = BugOrchestrator()


# ============================================================
# SAVE BUG TO DATABASE
# ============================================================

def save_bug_to_database(
    bug: BugSubmission,
    analysis_result: dict,
) -> Bug:
    """
    Save the submitted bug and its triage result
    into PostgreSQL.
    """

    triage = analysis_result.get("triage") or {}

    db_bug = Bug(
        title=bug.title.strip(),
        description=bug.description.strip(),
        stack_trace=bug.stack_trace,
        logs=bug.logs,
        environment=bug.environment,
        severity=triage.get("severity"),
        priority=triage.get("priority"),
        component=triage.get("component"),
    )

    db: Session = SessionLocal()

    try:
        db.add(db_bug)
        db.commit()
        db.refresh(db_bug)

        return db_bug

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# ============================================================
# SUBMIT BUG
# ============================================================

@router.post("/")
def submit_bug(bug: BugSubmission):
    """
    Submit a bug report, run the multi-agent
    analysis pipeline, and save the result to PostgreSQL.
    """

    # -----------------------------------------
    # 1. Process bug
    # -----------------------------------------

    processed_bug = process_bug(bug)

    # -----------------------------------------
    # 2. Run multi-agent analysis
    # -----------------------------------------

    analysis_result = bug_orchestrator.analyze_bug(bug)

    # -----------------------------------------
    # 3. Save bug + triage result to PostgreSQL
    # -----------------------------------------

    db_bug = save_bug_to_database(
        bug=bug,
        analysis_result=analysis_result,
    )

    # -----------------------------------------
    # 4. Return complete analysis result
    # -----------------------------------------

    return {
        "message": "Bug submitted successfully",
        "status": "success",
        "bug_id": db_bug.id,
        "bug": processed_bug,

        # Agent results
        "triage": analysis_result["triage"],
        "log_analysis": analysis_result["log_analysis"],

        # RAG results
        "historical_bugs": analysis_result["historical_bugs"],

        # Gemma AI diagnosis
        "ai_diagnosis": analysis_result["ai_diagnosis"],

        # Any pipeline errors
        "errors": analysis_result["errors"],
    }


# ============================================================
# UPLOAD BUG REPORT
# ============================================================

@router.post("/upload")
async def upload_bug_report(file: UploadFile = File(...)):
    """
    Upload a .txt or .log bug report file,
    run the bug analysis pipeline,
    and save the result to PostgreSQL.
    """

    # -----------------------------------------
    # 1. Validate file extension
    # -----------------------------------------

    allowed_extensions = {".txt", ".log"}

    filename = file.filename or ""

    extension = (
        f".{filename.rsplit('.', 1)[-1].lower()}"
        if "." in filename
        else ""
    )

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only .txt and .log files are supported.",
        )

    # -----------------------------------------
    # 2. Read file
    # -----------------------------------------

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    # -----------------------------------------
    # 3. Decode file
    # -----------------------------------------

    try:
        text = content.decode("utf-8")

    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File must be UTF-8 encoded text.",
        )

    # -----------------------------------------
    # 4. Validate extracted text
    # -----------------------------------------

    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="Uploaded file does not contain any readable text.",
        )

    # -----------------------------------------
    # 5. Process uploaded file
    # -----------------------------------------

    processed_upload = process_uploaded_bug(
        filename=filename,
        content=text,
    )

    # -----------------------------------------
    # 6. Create BugSubmission
    # -----------------------------------------

    bug = BugSubmission(
        title=f"Uploaded bug report: {filename}",
        description=text[:5000],
        stack_trace=text,
        logs=text,
        environment="Unknown",
    )

    # -----------------------------------------
    # 7. Run multi-agent analysis
    # -----------------------------------------

    analysis_result = bug_orchestrator.analyze_bug(bug)

    # -----------------------------------------
    # 8. Save uploaded bug to PostgreSQL
    # -----------------------------------------

    db_bug = save_bug_to_database(
        bug=bug,
        analysis_result=analysis_result,
    )

    # -----------------------------------------
    # 9. Return complete analysis result
    # -----------------------------------------

    return {
        "message": "Bug report uploaded and analyzed successfully",
        "status": "success",
        "bug_id": db_bug.id,
        "bug": processed_upload,

        # Agent results
        "triage": analysis_result["triage"],
        "log_analysis": analysis_result["log_analysis"],

        # RAG results
        "historical_bugs": analysis_result["historical_bugs"],

        # Gemma AI diagnosis
        "ai_diagnosis": analysis_result["ai_diagnosis"],

        # Any pipeline errors
        "errors": analysis_result["errors"],
    }


# ============================================================
# REAL-TIME DASHBOARD STATS
# ============================================================

@router.get("/stats")
def get_bug_stats():
    """
    Return real-time bug statistics from PostgreSQL.
    """

    db: Session = SessionLocal()

    try:

        # -----------------------------------------
        # Total number of bugs
        # -----------------------------------------

        total_bugs = db.query(Bug).count()

        # -----------------------------------------
        # Critical severity bugs
        # -----------------------------------------

        critical_bugs = (
            db.query(Bug)
            .filter(Bug.severity == "Critical")
            .count()
        )

        # -----------------------------------------
        # P0/P1 priority bugs
        # -----------------------------------------

        high_priority = (
            db.query(Bug)
            .filter(Bug.priority.in_(["P0", "P1"]))
            .count()
        )

        # -----------------------------------------
        # Bugs that have been analyzed
        # -----------------------------------------

        analyzed_bugs = (
            db.query(Bug)
            .filter(Bug.severity.isnot(None))
            .count()
        )

        return {
            "total_bugs": total_bugs,
            "critical_bugs": critical_bugs,
            "high_priority": high_priority,
            "analyzed_bugs": analyzed_bugs,
        }

    finally:
        db.close()


# ============================================================
# BUG HISTORY
# ============================================================

@router.get("/history")
def get_bug_history():
    """
    Return all previously submitted bugs
    from PostgreSQL, newest first.
    """

    db: Session = SessionLocal()

    try:

        bugs = (
            db.query(Bug)
            .order_by(Bug.created_at.desc())
            .all()
        )

        return {
            "status": "success",
            "count": len(bugs),
            "bugs": [
                {
                    "id": bug.id,
                    "title": bug.title,
                    "description": bug.description,
                    "severity": bug.severity,
                    "priority": bug.priority,
                    "component": bug.component,
                    "environment": bug.environment,
                    "created_at": bug.created_at.isoformat(),
                }
                for bug in bugs
            ],
        }

    finally:
        db.close()