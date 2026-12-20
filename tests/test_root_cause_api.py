
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.api import bugs as bugs_api


client = TestClient(app)


def get_mock_analysis_result(root_cause):
    return {
        "triage": {
            "severity": "High",
            "priority": "P1",
            "component": "Backend",
        },
        "log_analysis": {},
        "duplicate_detection": {},
        "root_cause": root_cause,
        "remediation": {},
        "historical_bugs": [],
        "ai_diagnosis": "Mock AI diagnosis",
        "errors": [],
        "timings": {
            "triage": 0.01,
            "historical_retrieval": 0.02,
            "root_cause": 0.01,
            "total": 0.05,
        },
    }


def setup_mock_api(monkeypatch, root_cause):
    analysis_result = get_mock_analysis_result(root_cause)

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
            "title": "Application connection failure",
            "description": "Application fails during execution.",
            "stack_trace": "ConnectionError: Database timeout",
            "logs": "ERROR: Database connection timeout",
            "environment": "Production",
        },
    )


def test_root_cause_api_identifies_connection_error(monkeypatch):
    root_cause = {
        "root_cause": (
            "The application is unable to establish a connection "
            "to the required backend service."
        ),
        "confidence": 0.85,
        "supporting_evidence": [
            "Most similar historical bug: 221",
            "Detected exception: ConnectionError",
            "Detected error message: Database connection timeout",
        ],
        "reasoning": (
            "The detected ConnectionError indicates that the "
            "application could not establish the required connection."
        ),
    }

    setup_mock_api(monkeypatch, root_cause)

    response = submit_test_bug()

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"

    result = data["root_cause"]

    assert result["root_cause"]
    assert 0.0 <= result["confidence"] <= 1.0
    assert isinstance(result["supporting_evidence"], list)
    assert len(result["supporting_evidence"]) > 0
    assert result["reasoning"]

    assert data["timings"]["total"] >= 0


def test_root_cause_api_identifies_null_pointer_exception(monkeypatch):
    root_cause = {
        "root_cause": (
            "A null object reference is being accessed during execution."
        ),
        "confidence": 0.85,
        "supporting_evidence": [
            "Most similar historical bug: 305",
            "Detected exception: NullPointerException",
        ],
        "reasoning": (
            "The log analysis identified a NullPointerException, "
            "indicating that an expected object reference was null."
        ),
    }

    setup_mock_api(monkeypatch, root_cause)

    response = submit_test_bug()

    assert response.status_code == 200

    data = response.json()

    result = data["root_cause"]

    assert result["root_cause"]
    assert result["confidence"] == 0.85
    assert isinstance(result["supporting_evidence"], list)
    assert len(result["supporting_evidence"]) > 0
    assert result["reasoning"]

    assert data["timings"]["total"] >= 0


def test_root_cause_api_handles_insufficient_historical_evidence(
    monkeypatch,
):
    root_cause = {
        "root_cause": (
            "Insufficient historical evidence to determine "
            "a probable root cause."
        ),
        "confidence": 0.30,
        "supporting_evidence": [],
        "reasoning": (
            "No relevant historical defects were retrieved, "
            "so the root cause cannot be confidently inferred."
        ),
    }

    setup_mock_api(monkeypatch, root_cause)

    response = submit_test_bug()

    assert response.status_code == 200

    data = response.json()

    result = data["root_cause"]

    assert result["root_cause"]
    assert result["confidence"] == 0.30
    assert result["supporting_evidence"] == []
    assert result["reasoning"]

    assert data["timings"]["total"] >= 0
