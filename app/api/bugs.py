
import json
import re
from pathlib import Path
from functools import lru_cache

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, Query, UploadFile
from fastapi.encoders import jsonable_encoder
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.bug import Bug
from app.orchestration.bug_orchestrator import BugOrchestrator
from app.schemas.bugs import (
    BugSubmission,
    ResolvedBugConfirmation,
)
from app.services.bug_processor import (
    process_bug,
    process_uploaded_bug,
)
from app.services.language_detector import detect_language
from app.services.resolved_bug_ingestion import (
    ingest_resolved_bug,
    get_chroma_collection,
)


router = APIRouter(
    prefix="/bugs",
    tags=["Bugs"],
)

bug_orchestrator = BugOrchestrator()


# ============================================================
# LANGUAGE DETECTION
# ============================================================

def get_bug_language(bug: BugSubmission) -> str:
    content = "\n".join(
        filter(
            None,
            [
                bug.title,
                bug.description,
                bug.stack_trace,
                bug.logs,
            ],
        )
    )

    return detect_language(content)


# ============================================================
# ENVIRONMENT EXTRACTION
# ============================================================

def extract_environment(content: str) -> str:
    match = re.search(
        r"^\s*Environment\s*:\s*(.+)$",
        content,
        re.IGNORECASE | re.MULTILINE,
    )

    return match.group(1).strip() if match else "Unknown"


# ============================================================
# SAVE BUG TO DATABASE
# ============================================================

def save_bug_to_database(
    bug: BugSubmission,
    analysis_result: dict,
    detected_language: str,
) -> Bug:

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
        detected_language=detected_language,
        analysis_result=jsonable_encoder(analysis_result),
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
# COMMON RESPONSE
# ============================================================

def build_analysis_response(
    db_bug: Bug,
    analysis_result: dict,
    bug_data,
    message: str,
):
    return {
        "message": message,
        "status": "success",
        "bug_id": db_bug.id,
        "detected_language": db_bug.detected_language,
        "bug": bug_data,
        "triage": analysis_result.get("triage"),
        "log_analysis": analysis_result.get("log_analysis"),
        "duplicate_detection": analysis_result.get("duplicate_detection"),
        "root_cause": analysis_result.get("root_cause"),
        "remediation": analysis_result.get("remediation"),
        "historical_bugs": analysis_result.get("historical_bugs", []),
        "ai_diagnosis": analysis_result.get("ai_diagnosis"),
        "errors": analysis_result.get("errors", []),
        "timings": analysis_result.get("timings", {}),
    }


# ============================================================
# SUBMIT BUG
# ============================================================

@router.post("/")
def submit_bug(bug: BugSubmission):

    processed_bug = process_bug(bug)

    analysis_result = bug_orchestrator.analyze_bug(bug)

    detected_language = get_bug_language(bug)

    db_bug = save_bug_to_database(
        bug=bug,
        analysis_result=analysis_result,
        detected_language=detected_language,
    )

    return build_analysis_response(
        db_bug=db_bug,
        analysis_result=analysis_result,
        bug_data=processed_bug,
        message="Bug submitted successfully",
    )


# ============================================================
# UPLOAD BUG REPORT
# ============================================================

@router.post("/upload")
async def upload_bug_report(file: UploadFile = File(...)):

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

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    try:
        text = content.decode("utf-8")

    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File must be UTF-8 encoded text.",
        )

    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="File does not contain readable text.",
        )

    processed_upload = process_uploaded_bug(
        filename=filename,
        content=text,
    )

    detected_environment = extract_environment(text)

    bug = BugSubmission(
        title=f"Uploaded bug report: {filename}",
        description=text[:5000],
        stack_trace=text,
        logs=text,
        environment=detected_environment,
    )

    analysis_result = bug_orchestrator.analyze_bug(bug)

    detected_language = detect_language(text)

    db_bug = save_bug_to_database(
        bug=bug,
        analysis_result=analysis_result,
        detected_language=detected_language,
    )

    return build_analysis_response(
        db_bug=db_bug,
        analysis_result=analysis_result,
        bug_data=processed_upload,
        message="Bug report uploaded and analyzed successfully",
    )


# ============================================================
# HUMAN-CONFIRMED RESOLUTION AND KNOWLEDGE BASE SYNC
# ============================================================

@router.post("/{bug_id}/knowledge-base")
def add_resolved_bug_to_knowledge_base(
    bug_id: int,
    confirmation: ResolvedBugConfirmation,
):

    resolution = confirmation.resolution.strip()
    root_cause = confirmation.root_cause.strip()
    fix = confirmation.fix.strip()

    if not resolution or not root_cause or not fix:
        raise HTTPException(
            status_code=400,
            detail="Resolution, root cause and fix cannot be empty.",
        )

    if confirmation.confirmed_resolved is not True:
        raise HTTPException(
            status_code=400,
            detail="Human resolution confirmation is required.",
        )

    db: Session = SessionLocal()

    try:
        db_bug = (
            db.query(Bug)
            .filter(Bug.id == bug_id)
            .first()
        )

        if db_bug is None:
            raise HTTPException(
                status_code=404,
                detail=f"Bug with ID {bug_id} was not found.",
            )

        analysis_result = dict(db_bug.analysis_result or {})

        resolution_data = {
            "resolution": resolution,
            "root_cause": root_cause,
            "fix": fix,
            "confirmed_resolved": True,
            "knowledge_base_status": "PENDING_VECTOR_SYNC",
        }

        # Save resolution in PostgreSQL first.
        analysis_result["resolution_tracking"] = resolution_data
        db_bug.analysis_result = analysis_result

        try:
            db.commit()
            db.refresh(db_bug)

        except Exception:
            db.rollback()
            raise HTTPException(
                status_code=500,
                detail="Could not save resolution confirmation.",
            )

        # Sync the confirmed bug with ChromaDB.
        try:
            result = ingest_resolved_bug(
                bug=db_bug,
                resolution=resolution,
                root_cause=root_cause,
                fix=fix,
                confirmed_resolved=True,
            )

        except Exception as error:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Resolution was saved in PostgreSQL, "
                    "but ChromaDB synchronization failed. "
                    "The record remains pending synchronization. "
                    f"Error: {str(error)}"
                ),
            )

        # Similar records require manual review.
        if result.get("duplicate_detected"):
            updated_result = dict(db_bug.analysis_result or {})
            updated_tracking = dict(
                updated_result.get("resolution_tracking", {})
            )

            updated_tracking["knowledge_base_status"] = "DUPLICATE_REVIEW"
            updated_tracking["duplicate_bug_id"] = result["duplicate_bug_id"]
            updated_tracking["duplicate_distance"] = result["duplicate_distance"]
            updated_tracking["last_sync_error"] = None

            updated_result["resolution_tracking"] = updated_tracking
            db_bug.analysis_result = updated_result

            try:
                db.commit()
                db.refresh(db_bug)

            except Exception:
                db.rollback()
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "Duplicate was detected, but its review status "
                        "could not be saved in PostgreSQL."
                    ),
                )

            return {
                "status": "duplicate_review",
                "message": (
                    "A similar resolved bug already exists. "
                    "Manual review is required before ingestion."
                ),
                "bug_id": bug_id,
                "resolution_tracking": updated_tracking,
                "knowledge_base": result,
            }

        # Mark the record as synced.
        updated_result = dict(db_bug.analysis_result or {})

        updated_tracking = dict(
            updated_result.get("resolution_tracking", {})
        )

        updated_tracking["knowledge_base_status"] = "SYNCED"
        updated_tracking["vector_id"] = result["bug_id"]
        updated_tracking["last_sync_error"] = None

        updated_result["resolution_tracking"] = updated_tracking
        db_bug.analysis_result = updated_result

        try:
            db.commit()
            db.refresh(db_bug)

        except Exception:
            db.rollback()
            raise HTTPException(
                status_code=503,
                detail=(
                    "ChromaDB synchronization succeeded, "
                    "but PostgreSQL status update failed. "
                    "Use the retry endpoint to reconcile the status."
                ),
            )

        return {
            "status": "success",
            "message": (
                "Bug resolution saved and synchronized successfully."
            ),
            "bug_id": bug_id,
            "resolution_tracking": updated_tracking,
            "knowledge_base": result,
        }

    finally:
        db.close()


# ============================================================
# RETRY FAILED KNOWLEDGE BASE SYNCHRONIZATION
# ============================================================

@router.post("/{bug_id}/knowledge-base/retry")
def retry_knowledge_base_sync(bug_id: int):

    db: Session = SessionLocal()

    try:
        db_bug = (
            db.query(Bug)
            .filter(Bug.id == bug_id)
            .first()
        )

        if db_bug is None:
            raise HTTPException(
                status_code=404,
                detail=f"Bug with ID {bug_id} was not found.",
            )

        analysis_result = dict(db_bug.analysis_result or {})
        tracking = dict(
            analysis_result.get("resolution_tracking") or {}
        )

        if not tracking:
            raise HTTPException(
                status_code=400,
                detail="No resolution tracking record found.",
            )

        if tracking.get("confirmed_resolved") is not True:
            raise HTTPException(
                status_code=400,
                detail="Human resolution confirmation is required.",
            )

        if tracking.get("knowledge_base_status") == "SYNCED":
            raise HTTPException(
                status_code=409,
                detail="This bug is already synced to the knowledge base.",
            )

        if tracking.get("knowledge_base_status") != "PENDING_VECTOR_SYNC":
            raise HTTPException(
                status_code=400,
                detail="This bug is not pending vector synchronization.",
            )

        try:
            result = ingest_resolved_bug(
                bug=db_bug,
                resolution=tracking["resolution"],
                root_cause=tracking["root_cause"],
                fix=tracking["fix"],
                confirmed_resolved=True,
            )

        except Exception as error:
            tracking["knowledge_base_status"] = "PENDING_VECTOR_SYNC"
            tracking["last_sync_error"] = str(error)

            analysis_result["resolution_tracking"] = tracking
            db_bug.analysis_result = analysis_result

            try:
                db.commit()
            except Exception:
                db.rollback()

            raise HTTPException(
                status_code=503,
                detail=(
                    "Knowledge base synchronization failed again. "
                    "The bug remains pending for another retry."
                ),
            )

        if result.get("duplicate_detected"):
            tracking["knowledge_base_status"] = "DUPLICATE_REVIEW"
            tracking["duplicate_bug_id"] = result["duplicate_bug_id"]
            tracking["duplicate_distance"] = result["duplicate_distance"]
            tracking["last_sync_error"] = None

            analysis_result["resolution_tracking"] = tracking
            db_bug.analysis_result = analysis_result

            try:
                db.commit()
                db.refresh(db_bug)

            except Exception:
                db.rollback()
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "Duplicate was detected, but its review status "
                        "could not be saved in PostgreSQL."
                    ),
                )

            return {
                "status": "duplicate_review",
                "message": (
                    "A similar bug already exists. "
                    "Manual review is required before ingestion."
                ),
                "bug_id": bug_id,
                "resolution_tracking": tracking,
                "knowledge_base": result,
            }

        tracking["knowledge_base_status"] = "SYNCED"
        tracking["vector_id"] = result["bug_id"]
        tracking["last_sync_error"] = None

        analysis_result["resolution_tracking"] = tracking
        db_bug.analysis_result = analysis_result

        try:
            db.commit()
            db.refresh(db_bug)

        except Exception:
            db.rollback()
            raise HTTPException(
                status_code=503,
                detail=(
                    "ChromaDB synchronization succeeded, "
                    "but PostgreSQL status update failed. "
                    "Retry synchronization to reconcile the status."
                ),
            )

        return {
            "status": "success",
            "message": (
                "Pending bug successfully synchronized "
                "with the historical knowledge base."
            ),
            "bug_id": bug_id,
            "vector_id": result["bug_id"],
            "knowledge_base_status": "SYNCED",
            "collection_count": result["collection_count"],
        }

    finally:
        db.close()


# ============================================================
# DASHBOARD STATS
# ============================================================

@router.get("/stats")
def get_bug_stats():

    db: Session = SessionLocal()

    try:
        total_bugs = db.query(Bug).count()

        critical_bugs = (
            db.query(Bug)
            .filter(Bug.severity == "Critical")
            .count()
        )

        high_priority = (
            db.query(Bug)
            .filter(Bug.priority.in_(["P0", "P1"]))
            .count()
        )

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
                    "detected_language": (
                        bug.detected_language or "Unknown"
                    ),
                    "created_at": bug.created_at.isoformat(),
                    "analysis_result": bug.analysis_result,
                }
                for bug in bugs
            ],
        }

    finally:
        db.close()


# ============================================================
# KNOWLEDGE BASE SEARCH
# ============================================================

@router.get("/knowledge-base/search")
def search_knowledge_base(
    q: str = Query(..., min_length=3, max_length=1000),
):

    query = q.strip()

    if len(query) < 3:
        raise HTTPException(
            status_code=422,
            detail="Search query must contain at least 3 characters.",
        )

    try:
        results = bug_orchestrator.rag_service.retrieve_similar_bugs(
            query=query,
        )

        return {
            "status": "success",
            "query": query,
            "count": len(results),
            "results": results,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Knowledge base search failed: {str(error)}",
        )


# ============================================================
# KNOWLEDGE BASE STATISTICS - OPTIMIZED
# ============================================================

@lru_cache(maxsize=1)
def get_historical_dataset_count():
    """
    Read the historical dataset count once and cache it.
    """

    historical_file = (
        Path(__file__).resolve().parents[2]
        / "data"
        / "processed"
        / "bugs.json"
    )

    if not historical_file.exists():
        return 0

    with historical_file.open("r", encoding="utf-8") as file:
        historical_data = json.load(file)

    return (
        len(historical_data)
        if isinstance(historical_data, list)
        else 0
    )


@router.get("/knowledge-base/stats")
def get_knowledge_base_stats():

    db: Session = SessionLocal()

    try:
        # Cached historical dataset count
        historical_count = get_historical_dataset_count()

        # Read only the JSON status field in PostgreSQL.
        status_column = (
            Bug.analysis_result["resolution_tracking"]
            ["knowledge_base_status"].as_string()
        )

        # Count records directly in the database.
        synced_count = (
            db.query(func.count(Bug.id))
            .filter(status_column == "SYNCED")
            .scalar() or 0
        )

        pending_count = (
            db.query(func.count(Bug.id))
            .filter(status_column == "PENDING_VECTOR_SYNC")
            .scalar() or 0
        )

        duplicate_review_count = (
            db.query(func.count(Bug.id))
            .filter(status_column == "DUPLICATE_REVIEW")
            .scalar() or 0
        )

        # Existing persistent ChromaDB collection
        collection_count = get_chroma_collection().count()

        return {
            "historical_dataset_count": historical_count,
            "chroma_collection_count": collection_count,
            "team_added_count": synced_count,
            "pending_sync_count": pending_count,
            "duplicate_review_count": duplicate_review_count,
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Knowledge base statistics failed: {str(error)}",
        )

    finally:
        db.close()


# ============================================================
# ASYNCHRONOUS BUG ANALYSIS
# The API returns the persisted bug ID immediately. The existing
# orchestrator runs in a FastAPI background task so the browser
# does not have to hold the submission request open.
# ============================================================

def _run_background_analysis(bug_id: int, bug: BugSubmission, detected_language: str):
    db: Session = SessionLocal()
    try:
        analysis_result = bug_orchestrator.analyze_bug(bug)
        db_bug = db.query(Bug).filter(Bug.id == bug_id).first()
        if db_bug is None:
            return
        db_bug.severity = (analysis_result.get("triage") or {}).get("severity")
        db_bug.priority = (analysis_result.get("triage") or {}).get("priority")
        db_bug.component = (analysis_result.get("triage") or {}).get("component")
        db_bug.detected_language = detected_language
        db_bug.analysis_result = {
            **analysis_result,
            "analysis_status": "completed",
        }
        db.commit()
    except Exception as error:
        db.rollback()
        db_bug = db.query(Bug).filter(Bug.id == bug_id).first()
        if db_bug is not None:
            db_bug.analysis_result = {
                "analysis_status": "failed",
                "analysis_error": str(error),
                "errors": [{"stage": "orchestrator", "error": str(error)}],
            }
            db.commit()
    finally:
        db.close()


@router.post("/async", status_code=202)
def submit_bug_async(bug: BugSubmission, background_tasks: BackgroundTasks):
    detected_language = get_bug_language(bug)
    db: Session = SessionLocal()
    try:
        db_bug = Bug(
            title=bug.title.strip(),
            description=bug.description.strip(),
            stack_trace=bug.stack_trace,
            logs=bug.logs,
            environment=bug.environment,
            detected_language=detected_language,
            analysis_result={"analysis_status": "processing"},
        )
        db.add(db_bug)
        db.commit()
        db.refresh(db_bug)
        bug_id = db_bug.id
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    background_tasks.add_task(
        _run_background_analysis,
        bug_id,
        bug,
        detected_language,
    )
    return {
        "status": "accepted",
        "message": "Bug saved. Diagnosis is running in the background.",
        "bug_id": bug_id,
        "id": bug_id,
        "title": bug.title,
        "description": bug.description,
        "stack_trace": bug.stack_trace,
        "logs": bug.logs,
        "environment": bug.environment,
        "analysis_status": "processing",
        "analysis_result": {"analysis_status": "processing"},
    }


@router.get("/{bug_id}/status")
def get_bug_analysis_status(bug_id: int):
    db: Session = SessionLocal()
    try:
        bug = db.query(Bug).filter(Bug.id == bug_id).first()
        if bug is None:
            raise HTTPException(status_code=404, detail="Bug not found.")
        result = dict(bug.analysis_result or {})
        status = result.get("analysis_status")
        if not status:
            status = "completed" if result.get("triage") or result.get("remediation") else "processing"
        return {
            "bug_id": bug.id,
            "analysis_status": status,
            "current_stage": result.get("current_stage"),
            "analysis_error": result.get("analysis_error"),
            "analysis_result": result,
        }
    finally:
        db.close()
