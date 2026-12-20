
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.api import bugs as bugs_api
from app.core.config import settings
from app.main import app
from app.models.bug import Base, Bug


def test_hindi_upload_to_diagnosis_e2e(monkeypatch):

    # Connect only to the dedicated test database
    test_url = make_url(settings.DATABASE_URL).set(
        database="bug_diagnosis_test"
    )

    assert test_url.database == "bug_diagnosis_test"

    engine = create_engine(test_url)

    try:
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

        monkeypatch.setattr(
            bugs_api,
            "SessionLocal",
            TestSessionLocal,
        )

        client = TestClient(app)

        hindi_report = """
Bug: Login authentication failure

Description:
जब उपयोगकर्ता सही पासवर्ड और OTP दर्ज करता है,
तब भी एप्लिकेशन में लॉगिन नहीं होता है।
इसके बजाय "Invalid authentication token"
त्रुटि दिखाई देती है। यह समस्या हर बार होती है।

Environment: Python 3.12, Windows

Traceback (most recent call last):
  File "app/services/auth.py", line 42, in login
    validate_token(token)

ValueError: Invalid authentication token
"""

        response = client.post(
            "/bugs/upload",
            files={
                "file": (
                    "hindi_login_failure.txt",
                    hindi_report.encode("utf-8"),
                    "text/plain",
                )
            },
        )

        assert response.status_code == 200, response.text

        result = response.json()

        # Verify successful processing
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

        # Verify programming language detection
        assert result["detected_language"] == "Python"

        # Verify Hindi content was preserved in PostgreSQL
        with TestSessionLocal() as db:
            saved_bug = db.get(Bug, result["bug_id"])

            assert saved_bug is not None
            assert saved_bug.description is not None
            assert "सही पासवर्ड और OTP" in saved_bug.description
            assert "लॉगिन नहीं होता है" in saved_bug.description

            assert saved_bug.detected_language == "Python"
            assert saved_bug.analysis_result is not None

        # Print AI output for manual semantic evaluation
        print("\n========== HINDI E2E RESULT ==========")
        print("Database:", current_db)
        print("Bug ID:", result["bug_id"])
        print("Detected language:", result["detected_language"])

        print("\nLOG ANALYSIS:")
        print(result["log_analysis"])

        print("\nROOT CAUSE:")
        print(result["root_cause"])

        print("\nREMEDIATION:")
        print(result["remediation"])

        print("\nAI DIAGNOSIS:")
        print(result["ai_diagnosis"])

        print("\nTIMINGS:")
        print(result["timings"])

        print("======================================")

    finally:
        engine.dispose()
