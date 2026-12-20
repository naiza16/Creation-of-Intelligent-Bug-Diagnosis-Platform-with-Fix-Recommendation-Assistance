
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import app
from app.api import bugs as bugs_api


client = TestClient(app)


def get_mock_analysis_result(duplicate_detection):
    return {
        "triage": {
            "severity": "High",
            "priority": "P1",
            "component": "Backend",
        },
        "log_analysis": {},
        "duplicate_detection": duplicate_detection,
        "root_cause": {},
        "remediation": {},
        "historical_bugs": [],
        "ai_diagnosis": "Mock AI diagnosis",
        "errors": [],
        "timings": {
            "triage": 0.01,
            "historical_retrieval": 0.02,
            "duplicate_detection": 0.01,
            "total": 0.05,
        },
    }


def setup_mock_api(monkeypatch, duplicate_detection):
    analysis_result = get_mock_analysis_result(duplicate_detection)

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


def test_duplicate_detection_api_identifies_duplicate(monkeypatch):
    duplicate_detection = {
        "is_duplicate": True,
        "similar_bug_id": "221",
        "similarity": 0.85,
        "confidence": 0.90,
        "reasoning": "A similar historical bug was found.",
        "evidence": [
            "Best historical bug distance: 0.1765",
            "Configured duplicate threshold: 1.0500",
            "Historical bug resolution: FIXED",
        ],
    }

    setup_mock_api(monkeypatch, duplicate_detection)

    response = submit_test_bug()

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"

    result = data["duplicate_detection"]

    assert result["is_duplicate"] is True
    assert result["similar_bug_id"] == "221"
    assert result["similarity"] >= 0.0
    assert 0.0 <= result["confidence"] <= 1.0
    assert result["reasoning"]
    assert isinstance(result["evidence"], list)
    assert len(result["evidence"]) > 0

    assert "timings" in data
    assert data["timings"]["total"] >= 0


def test_duplicate_detection_api_identifies_non_duplicate(monkeypatch):
    duplicate_detection = {
        "is_duplicate": False,
        "similar_bug_id": "305",
        "similarity": 0.40,
        "confidence": 0.80,
        "reasoning": "The best historical match is above the duplicate threshold.",
        "evidence": [
            "Best historical bug distance: 1.5000",
            "Configured duplicate threshold: 1.0500",
        ],
    }

    setup_mock_api(monkeypatch, duplicate_detection)

    response = submit_test_bug()

    assert response.status_code == 200

    data = response.json()

    result = data["duplicate_detection"]

    assert result["is_duplicate"] is False
    assert result["similar_bug_id"] == "305"
    assert result["similarity"] >= 0.0
    assert 0.0 <= result["confidence"] <= 1.0
    assert result["reasoning"]
    assert isinstance(result["evidence"], list)

    assert data["timings"]["total"] >= 0


def test_duplicate_detection_api_handles_no_similar_bugs(monkeypatch):
    duplicate_detection = {
        "is_duplicate": False,
        "similar_bug_id": None,
        "similarity": 0.0,
        "confidence": 0.95,
        "reasoning": "No similar historical bugs were found.",
        "evidence": [],
    }

    setup_mock_api(monkeypatch, duplicate_detection)

    response = submit_test_bug()

    assert response.status_code == 200

    data = response.json()

    result = data["duplicate_detection"]

    assert result["is_duplicate"] is False
    assert result["similar_bug_id"] is None
    assert result["similarity"] == 0.0
    assert result["confidence"] == 0.95
    assert result["reasoning"]
    assert result["evidence"] == []

    assert data["timings"]["total"] >= 0
