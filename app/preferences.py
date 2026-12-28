"""Saved settings and profile for the bug diagnosis platform.

Usage in your FastAPI app (main.py):
    from preferences import router as preferences_router
    app.include_router(preferences_router)

Usage inside your agents:
    from preferences import get_settings
    cfg = get_settings()
    cfg["duplicate_threshold"]   # 85
"""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

DB_PATH = Path(__file__).with_name("app_preferences.db")

router = APIRouter(tags=["preferences"])


class Settings(BaseModel):
    # Similarity thresholds (percent)
    duplicate_threshold: int = Field(85, ge=50, le=100)
    related_threshold: int = Field(65, ge=30, le=99)
    # Analysis
    min_confidence: int = Field(40, ge=0, le=100)
    similar_bugs_to_retrieve: int = Field(5, ge=1, le=20)
    run_duplicate_check: bool = True
    suggest_fixes: bool = True
    # Privacy
    mask_secrets: bool = True
    mask_emails: bool = True
    # Knowledge base growth
    require_approval: bool = True
    block_duplicates: bool = True
    require_confirmed_fix: bool = True
    # Defaults
    default_environment: Literal["Production", "Staging", "Development"] = "Production"
    default_months: Literal[3, 6, 12, 24, 60] = 12
    # Notifications (stored preferences)
    alert_critical: bool = True
    alert_fix_ready: bool = False
    weekly_summary: bool = True


class Profile(BaseModel):
    full_name: str = Field("", max_length=80)
    email: str = Field("", max_length=120)
    role: Literal["Developer", "QA engineer", "Team lead", "Manager", "Student"] = "Developer"
    team: str = Field("", max_length=80)
    timezone: str = Field("UTC", max_length=60)
    start_page: Literal["/", "/submit-bug", "/bug-history", "/analytics"] = "/"


def _dump(model) -> dict:
    return model.model_dump() if hasattr(model, "model_dump") else model.dict()


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS preferences ("
        "key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )
    return conn


def _load(key: str, model) -> dict:
    defaults = _dump(model())
    with closing(_connect()) as conn:
        row = conn.execute("SELECT value FROM preferences WHERE key = ?", (key,)).fetchone()
    if not row:
        return defaults
    try:
        stored = json.loads(row[0])
    except json.JSONDecodeError:
        return defaults
    return {**defaults, **{k: v for k, v in stored.items() if k in defaults}}


def _save(key: str, values: dict) -> dict:
    with closing(_connect()) as conn, conn:
        conn.execute(
            "INSERT INTO preferences (key, value, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
            (key, json.dumps(values), datetime.now(timezone.utc).isoformat()),
        )
    return values


def get_settings() -> dict:
    """Current settings as a dict. Import this in your agents."""
    return _load("settings", Settings)


def get_profile() -> dict:
    return _load("profile", Profile)


@router.get("/settings")
def read_settings():
    return get_settings()


@router.put("/settings")
def update_settings(body: Settings):
    values = _dump(body)
    if values["related_threshold"] >= values["duplicate_threshold"]:
        raise HTTPException(422, "The related threshold must be lower than the duplicate threshold.")
    return _save("settings", values)


@router.post("/settings/reset")
def reset_settings():
    return _save("settings", _dump(Settings()))


@router.get("/profile")
def read_profile():
    return get_profile()


@router.put("/profile")
def update_profile(body: Profile):
    values = _dump(body)
    values["full_name"] = values["full_name"].strip()
    values["email"] = values["email"].strip()
    if values["email"] and ("@" not in values["email"] or " " in values["email"]):
        raise HTTPException(422, "Enter a valid email address.")
    return _save("profile", values)