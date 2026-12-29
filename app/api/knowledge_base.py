
from fastapi import APIRouter
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.bug import Bug


router = APIRouter(
    prefix="/bugs/knowledge-base",
    tags=["Knowledge Base"],
)


@router.get("/bugs")
def get_knowledge_base_bugs():

    db: Session = SessionLocal()

    try:
        status_expression = (
            Bug.analysis_result["resolution_tracking"]
            ["knowledge_base_status"].as_string()
        )

        rows = (
            db.query(
                Bug.id,
                Bug.title,
                status_expression.label("knowledge_base_status"),
            )
            .order_by(Bug.created_at.desc())
            .all()
        )

        bugs = [
            {
                "id": row.id,
                "title": row.title,
                "knowledge_base_status": (
                    row.knowledge_base_status or "NOT_ADDED"
                ),
            }
            for row in rows
        ]

        return {
            "status": "success",
            "count": len(bugs),
            "bugs": bugs,
        }

    finally:
        db.close()
