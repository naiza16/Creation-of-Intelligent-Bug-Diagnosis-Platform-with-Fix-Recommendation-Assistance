
from datetime import date

from fastapi import APIRouter, Query, HTTPException

from app.core.database import SessionLocal
from app.services.analytics_service import get_defect_analytics

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"]
)


@router.get("/defects")
def defect_analytics(
    months: int = Query(default=12, ge=1, le=60),
    component: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    exception_type: str | None = Query(default=None),
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date cannot be later than end_date"
        )

    db = SessionLocal()

    try:
        return get_defect_analytics(
            db=db,
            months=months,
            component=component,
            severity=severity,
            priority=priority,
            exception_type=exception_type,
            start_date=start_date,
            end_date=end_date,
        )
    finally:
        db.close()
