from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.api import bugs as bugs_api
from app.core.config import settings
from app.main import app
from app.models.bug import Base, Bug


def test_real_upload_to_diagnosis_e2e(monkeypatch):
    # Connect ONLY to the dedicated test database
    test_url = make_url(settings.DATABASE_URL).set(
        database="bug_diagnosis_test"
    )

    assert test_url.database == "bug_diagnosis_test"

    engine = create_engine(test_url)

    try:
        # Verify database identity before creating tables or saving data
        with engine.connect() as connection:
            current_db = connection.exec_driver_sql(
                "SELECT current_database()"
            ).scalar_one()

        assert current_db == "bug_diagnosis_test"

        Base.metadata.create_all(bind=engine)

        TestSessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=engine,
        )

        # Replace only the API's database session
        monkeypatch.setattr(
            bugs_api,
            "SessionLocal",
            TestSessionLocal,
        )

        client = TestClient(app)

        sample_report = """
Bug: Login authentication failure

Description:
The application crashes when a user attempts to log in.

Environment: Python 3.12, Windows

Traceback (most recent call last):
  File "app/services/auth.py", line 42, in login
    raise ValueError("Invalid authentication token")

ValueError: Invalid authentication token
"""

        response = client.post(
            "/bugs/upload",
            files={
                "file": (
                    "e2e_login_failure.txt",
                    sample_report,
                    "text/plain",
                )
            },
        )

        assert response.status_code == 200, response.text

        result = response.json()

        # Verify API response
        assert result["status"] == "success"
        assert result["bug_id"] is not None

        assert result["triage"] is not None
        assert result["log_analysis"] is not None
        assert result["duplicate_detection"] is not None
        assert result["root_cause"] is not None
        assert result["remediation"] is not None
        assert result["ai_diagnosis"]

        assert result["timings"]
        assert result["errors"] == []

        # Verify the record was saved in the test database
        with TestSessionLocal() as db:
            saved_bug = db.get(Bug, result["bug_id"])

            assert saved_bug is not None
            assert saved_bug.title == (
                "Uploaded bug report: e2e_login_failure.txt"
            )
            assert saved_bug.detected_language is not None
            assert saved_bug.analysis_result is not None

        print("Upload-to-diagnosis E2E test passed!")
        print("Test database:", current_db)
        print("Saved bug ID:", result["bug_id"])

    finally:
        engine.dispose()
