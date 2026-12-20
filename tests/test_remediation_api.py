
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.api import bugs as bugs_api


client = TestClient(app)


def get_mock_analysis_result(remediation):
    return {
        "triage": {
            "severity": "High",
            "priority": "P1",
            "component": "Backend",
        },
        "log_analysis": {},
        "duplicate_detection": {},
        "root_cause": {},
        "remediation": remediation,
        "historical_bugs": [],
        "ai_diagnosis": "Mock AI diagnosis",
        "errors": [],
        "timings": {
            "triage": 0.01,
            "historical_retrieval": 0.02,
            "remediation": 0.01,
            "total": 0.05,
        },
    }


def setup_mock_api(monkeypatch, remediation):
    analysis_result = get_mock_analysis_result(remediation)

    monkeypatch.setattr(
        bugs_api,
        "process_bug",
        lambda bug: {
            "title": bug.title,
            "description": bug.description,
        },
    )

    monkeypatch.setattr(
        bugs_api.bug_orchestrator,
        "analyze_bug",
        lambda bug: analysis_result,
    )

    monkeypatch.setattr(
        bugs_api,
        "get_bug_language",
        lambda bug: "Python",
    )

    monkeypatch.setattr(
        bugs_api,
        "save_bug_to_database",
        lambda bug, analysis_result, detected_language: SimpleNamespace(
            id=101,
            detected_language=detected_language,
        ),
    )


def submit_test_bug():
    return client.post(
        "/bugs/",
        json={
            "title": "Database connection failure",
            "description": "Application fails to connect to database.",
            "stack_trace": "ConnectionError: Database timeout",
            "logs": "ERROR: Database connection timeout",
            "environment": "Production",
        },
    )


def test_remediation_api_returns_recommended_fix(monkeypatch):
    remediation = {
        "recommended_fix": (
            "Verify database connection settings and ensure "
            "the database service is reachable."
        ),
        "alternative_fixes": [
            "Increase the database connection timeout.",
            "Verify network connectivity between application and database.",
        ],
        "investigation_steps": [
            "Check database server availability.",
            "Verify database credentials.",
            "Inspect application connection logs.",
        ],
        "confidence": 0.90,
        "supporting_evidence": [
            "Historical database connection failure.",
            "Detected ConnectionError in application logs.",
        ],
        "reasoning": (
            "The detected connection error indicates a possible "
            "database connectivity issue."
        ),
    }

    setup_mock_api(monkeypatch, remediation)

    response = submit_test_bug()

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"

    result = data["remediation"]

    assert result["recommended_fix"]
    assert isinstance(result["alternative_fixes"], list)
    assert len(result["alternative_fixes"]) > 0

    assert isinstance(result["investigation_steps"], list)
    assert len(result["investigation_steps"]) > 0

    assert 0.0 <= result["confidence"] <= 1.0

    assert isinstance(result["supporting_evidence"], list)
    assert len(result["supporting_evidence"]) > 0

    assert result["reasoning"]

    assert data["timings"]["total"] >= 0


def test_remediation_api_returns_multiple_fix_options(monkeypatch):
    remediation = {
        "recommended_fix": (
            "Initialize the database connection before executing queries."
        ),
        "alternative_fixes": [
            "Implement connection pooling.",
            "Add retry handling for temporary connection failures.",
            "Validate database configuration during application startup.",
        ],
        "investigation_steps": [
            "Inspect database initialization.",
            "Review connection pool configuration.",
        ],
        "confidence": 0.85,
        "supporting_evidence": [
            "Similar historical backend connectivity defects."
        ],
        "reasoning": (
            "The recommended fix addresses the connection initialization "
            "problem indicated by the available evidence."
        ),
    }

    setup_mock_api(monkeypatch, remediation)

    response = submit_test_bug()

    assert response.status_code == 200

    data = response.json()

    result = data["remediation"]

    assert result["recommended_fix"]
    assert len(result["alternative_fixes"]) == 3
    assert len(result["investigation_steps"]) == 2
    assert 0.0 <= result["confidence"] <= 1.0
    assert result["reasoning"]

    assert data["timings"]["total"] >= 0


def test_remediation_api_handles_empty_optional_lists(monkeypatch):
    remediation = {
        "recommended_fix": (
            "Inspect the database connection configuration."
        ),
        "alternative_fixes": [],
        "investigation_steps": [],
        "confidence": 0.50,
        "supporting_evidence": [],
        "reasoning": (
            "Available evidence is limited, so the recommended "
            "fix should be investigated before implementation."
        ),
    }

    setup_mock_api(monkeypatch, remediation)

    response = submit_test_bug()

    assert response.status_code == 200

    data = response.json()

    result = data["remediation"]

    assert result["recommended_fix"]
    assert result["alternative_fixes"] == []
    assert result["investigation_steps"] == []
    assert result["supporting_evidence"] == []
    assert 0.0 <= result["confidence"] <= 1.0
    assert result["reasoning"]

    assert data["timings"]["total"] >= 0
